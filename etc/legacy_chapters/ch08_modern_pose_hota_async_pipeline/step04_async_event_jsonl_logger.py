"""Ch05 Step 04: asyncio.Queue 비동기 포즈 이벤트 파이프라인 & 관제 연동 JSONL 직렬화 검증.

기능 목적:
    다중 카메라 실시간 관제 환경에서 프레임 추론(Producer)과 알림/로그 기록(Consumer)을
    `asyncio.Queue` 코루틴 파이프라인으로 비동기 디커플링하고,
    관제 시스템 연동용 표준 JSON Lines(`.jsonl`) 포맷의 직렬화·역직렬화 스키마 무결성을 검증합니다.

핵심 수식/원리:
    1. Asyncio Producer-Consumer 패턴:
       - `asyncio.Queue(maxsize=8)`로 비동기 백프레셔(Backpressure) 유지
       - `producer()` 코루틴이 프레임 메타데이터를 enqueue, `consumer()` 코루틴이 행동·위험도를 산출
       - 종료 센티넬 `{"stop": True}` 및 `await queue.join()`으로 유실 없는 안전 종료(Graceful Shutdown)
    2. JSONL (JSON Lines) 관제 로그 포맷:
       한 줄에 하나의 독립된 JSON 이벤트 레코드를 기록해 스트리밍 파싱 및 Kafka/Elastic 적재에 최적화
       (기존 `02_expert.py`의 `ch04_tracking_events.jsonl`과 충돌하지 않도록 별도 `step04_preview_events.jsonl` 사용)

기존 파일과의 연결점:
    - `02_expert.py`의 `_run_async_pose_pipeline()` 및 JSONL 저장부를 독립 실습·검증 모듈로 분리했습니다.
"""

from __future__ import annotations

import asyncio
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import OUTPUT_DIR, load_worker_keypoints_seq

REQUIRED_EVENT_KEYS = {
    "camera_id",
    "frame_idx",
    "timestamp_sec",
    "global_id",
    "action",
    "fall_score",
    "attention_weight",
}


@dataclass
class PoseEvent:
    camera_id: str
    frame_idx: int
    timestamp_sec: float
    global_id: int
    action: str
    fall_score: float
    attention_weight: float


def _point_in_zone(pt: tuple[float, float], polygon: list[list[float]]) -> bool:
    x, y = pt
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _detect_action(item: dict, restricted_zone: list[list[float]]) -> tuple[str, float]:
    box = item["box"]
    cx, cy = 0.5 * (float(box[0]) + float(box[2])), 0.5 * (float(box[1]) + float(box[3]))
    in_zone = _point_in_zone((cx, cy), restricted_zone)
    score = (
        0.35 * min(1.0, float(item["aspect_ratio"]) / 1.8)
        + 0.40 * min(1.0, float(item["torso_tilt_deg"]) / 75.0)
        + 0.25 * min(1.0, max(0.0, float(item["drop_velocity"])) / 20.0)
    )
    if score >= 0.6:
        action = "fall"
    elif in_zone:
        action = "intrusion"
    else:
        action = "walk"
    return action, round(float(score), 4)


async def _run_async_queue_pipeline(
    sequence: list[dict],
    restricted_zone: list[list[float]],
    queue_maxsize: int = 8,
) -> list[PoseEvent]:
    """asyncio.Queue 생산자-소비자 코루틴으로 포즈 이벤트 스트림을 처리합니다."""
    q: asyncio.Queue[dict] = asyncio.Queue(maxsize=queue_maxsize)
    raw_items: list[tuple[dict, str, float]] = []

    async def producer() -> None:
        for item in sequence:
            await q.put(item)

    async def consumer() -> None:
        while True:
            item = await q.get()
            if item.get("stop"):
                q.task_done()
                break
            action, score = _detect_action(item, restricted_zone)
            raw_items.append((item, action, score))
            q.task_done()

    prod_task = asyncio.create_task(producer())
    cons_task = asyncio.create_task(consumer())
    await prod_task
    await q.put({"stop": True})
    await q.join()
    await cons_task

    scores = np.asarray([s for _, _, s in raw_items], dtype=np.float64)
    shifted = scores * 4.0 - np.max(scores * 4.0)
    weights = np.exp(shifted) / np.sum(np.exp(shifted))

    return [
        PoseEvent(
            camera_id="cam-01",
            frame_idx=int(item["frame_idx"]),
            timestamp_sec=float(item["timestamp_sec"]),
            global_id=int(item["global_id"]),
            action=action,
            fall_score=score,
            attention_weight=round(float(w), 5),
        )
        for (item, action, score), w in zip(raw_items, weights)
    ]


def run_step() -> dict:
    """asyncio.Queue 이벤트 생성 및 별도 JSONL 파일 직렬화·스키마 역직렬화 검증을 수행합니다."""
    seed_everything(42)
    data = load_worker_keypoints_seq()

    with measure_latency("step04_async_event_jsonl_logger") as timer:
        # [1단계] asyncio.Queue 비동기 파이프라인 실행
        events = asyncio.run(_run_async_queue_pipeline(data["sequence"], data["restricted_zone"], queue_maxsize=8))

        # [2단계] 기존 02_expert.py 출력과 분리된 step04_preview_events.jsonl 기록
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = OUTPUT_DIR / "step04_preview_events.jsonl"
        serialized_lines = [json.dumps(asdict(ev), ensure_ascii=False) for ev in events]
        out_path.write_text("\n".join(serialized_lines) + "\n", encoding="utf-8")

        # [3단계] JSONL 파일 재로딩 후 모든 라인의 스키마 필수 키 검증
        loaded_lines = out_path.read_text(encoding="utf-8").strip().splitlines()
        schema_valid = 0
        action_counts: dict[str, int] = {}
        for line in loaded_lines:
            parsed = json.loads(line)
            if REQUIRED_EVENT_KEYS.issubset(parsed.keys()):
                schema_valid += 1
            act = str(parsed["action"])
            action_counts[act] = action_counts.get(act, 0) + 1

        # [4단계] 비동기 스트림 낙상 위험도·어텐션 가중치·기록된 행동 분포 시각화
        vis_path = plot_and_show_panels(
            [
                {"title": "Fall Score Stream", "y": [ev.fall_score for ev in events], "kind": "line"},
                {"title": "Attention Weight Stream", "y": [ev.attention_weight for ev in events], "kind": "bar"},
                {
                    "title": "Logged Event Actions",
                    "y": [float(action_counts.get(k, 0)) for k in ("walk", "intrusion", "fall")],
                    "x": ["walk", "intrusion", "fall"],
                    "kind": "bar",
                },
            ],
            "ch08_step04_async_jsonl.png",
            suptitle="Ch08 Step04: Async Event Queue & JSONL Stream",
        )

    return {
        "step": "step04",
        "feature": "async_event_jsonl_logger",
        "queued_events": len(events),
        "written_lines": len(loaded_lines),
        "schema_valid_lines": schema_valid,
        "all_lines_valid": bool(schema_valid == len(events) and len(events) > 0),
        "action_counts": action_counts,
        "output_path": str(out_path.relative_to(_REPO_ROOT)),
        "visual_output": str(vis_path.relative_to(_REPO_ROOT)),
        "sample_jsonl_record": loaded_lines[-1] if loaded_lines else "",
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch05 Step04: Async Queue & JSONL Event Logger", run_step())

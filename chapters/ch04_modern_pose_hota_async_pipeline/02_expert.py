"""Ch04 Expert: 포즈 낙상 감지, IDF1/HOTA 평가기, Cross-Camera Re-ID 및 비동기 추론 큐."""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict, dataclass

import numpy as np
from pydantic import BaseModel, Field

from shared.env_config import measure_latency, print_report, seed_everything


class PipelineConfig(BaseModel):
    frame_stride: int = Field(default=2, ge=1, le=10)
    queue_maxsize: int = Field(default=4, ge=1, le=64)
    sync_window_sec: float = Field(default=0.25, gt=0.0, le=5.0)
    seed: int = Field(default=42)


@dataclass
class PoseEvent:
    camera_id: str
    frame_idx: int
    timestamp_sec: float
    global_id: int
    action: str
    fall_score: float


def compute_idf1_and_hota(
    gt_frames: list[dict[int, int]],
    pred_frames: list[dict[int, int]],
) -> dict[str, float]:
    """단순화된 매칭 ID 로그({entity_id: track_or_gt_id})로부터 IDF1과 HOTA를 계산합니다.

    gt_frames[t] = {slot_id: gt_id}, pred_frames[t] = {slot_id: pred_id}
    """
    idtp = idfp = idfn = 0
    pair_counts: dict[tuple[int, int], int] = {}
    gt_total = pred_total = 0

    for g_map, p_map in zip(gt_frames, pred_frames):
        gt_total += len(g_map)
        pred_total += len(p_map)
        for slot, gid in g_map.items():
            if slot in p_map:
                pid = p_map[slot]
                pair_counts[(gid, pid)] = pair_counts.get((gid, pid), 0) + 1
                idtp += 1
            else:
                idfn += 1
        for slot in p_map:
            if slot not in g_map:
                idfp += 1

    det_a = idtp / max(1, idtp + idfp + idfn)
    # ID별 최다 일치 쌍 기반 AssA 근사
    gt_counts: dict[int, int] = {}
    pred_counts: dict[int, int] = {}
    for (gid, pid), cnt in pair_counts.items():
        gt_counts[gid] = gt_counts.get(gid, 0) + cnt
        pred_counts[pid] = pred_counts.get(pid, 0) + cnt
    ass_scores = [
        cnt / max(1, gt_counts[gid] + pred_counts[pid] - cnt)
        for (gid, pid), cnt in pair_counts.items()
    ]
    ass_a = float(np.mean(ass_scores)) if ass_scores else 0.0
    hota = float(np.sqrt(max(0.0, det_a * ass_a)))
    idf1 = (2.0 * idtp) / max(1, gt_total + pred_total)
    return {
        "det_a": round(det_a, 4),
        "ass_a": round(ass_a, 4),
        "hota": round(hota, 4),
        "idf1": round(idf1, 4),
    }


def cross_camera_reid(
    cam_a_records: list[dict],
    cam_b_records: list[dict],
    max_dt_sec: float = 0.25,
    sim_threshold: float = 0.75,
) -> list[dict]:
    """타임스탬프 동기화 + 코사인 유사도 기반 Cross-Camera Re-ID 매칭."""
    matches: list[dict] = []
    for ra in cam_a_records:
        ea = ra["embedding"] / (np.linalg.norm(ra["embedding"]) + 1e-8)
        best_sim, best_rb = -1.0, None
        for rb in cam_b_records:
            if abs(ra["ts"] - rb["ts"]) > max_dt_sec:
                continue
            eb = rb["embedding"] / (np.linalg.norm(rb["embedding"]) + 1e-8)
            sim = float(np.dot(ea, eb))
            if sim > best_sim:
                best_sim, best_rb = sim, rb
        if best_rb is not None and best_sim >= sim_threshold:
            matches.append(
                {
                    "cam_a_id": ra["id"],
                    "cam_b_id": best_rb["id"],
                    "cosine_sim": round(best_sim, 4),
                }
            )
    return matches


def detect_pose_action(aspect_ratio: float, torso_tilt_deg: float, drop_velocity: float) -> tuple[str, float]:
    """종횡비, 몸통 기울기, 수직 하강 속도를 결합한 낙상 점수 계산."""
    score = 0.35 * min(1.0, aspect_ratio / 1.8) + 0.4 * min(1.0, torso_tilt_deg / 75.0) + 0.25 * min(1.0, max(0.0, drop_velocity) / 20.0)
    action = "fall" if score >= 0.6 else "normal"
    return action, round(float(score), 4)


async def _run_async_sampling_pipeline(cfg: PipelineConfig) -> list[PoseEvent]:
    """asyncio.Queue 기반 프레임 샘플링 및 이벤트 JSON 로깅 시뮬레이션."""
    queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=cfg.queue_maxsize)
    events: list[PoseEvent] = []

    async def producer() -> None:
        for idx in range(12):
            if idx % cfg.frame_stride != 0:
                continue
            is_fall = idx >= 8
            item = {
                "camera_id": "cam-01",
                "frame_idx": idx,
                "timestamp_sec": round(idx * 0.1, 2),
                "global_id": 101,
                "aspect_ratio": 2.1 if is_fall else 0.42,
                "torso_tilt_deg": 78.0 if is_fall else 8.0,
                "drop_velocity": 22.0 if is_fall else 1.0,
            }
            await queue.put(item)

    async def consumer() -> None:
        while True:
            item = await queue.get()
            if item.get("stop"):
                queue.task_done()
                break
            action, score = detect_pose_action(item["aspect_ratio"], item["torso_tilt_deg"], item["drop_velocity"])
            events.append(
                PoseEvent(
                    camera_id=item["camera_id"],
                    frame_idx=item["frame_idx"],
                    timestamp_sec=item["timestamp_sec"],
                    global_id=item["global_id"],
                    action=action,
                    fall_score=score,
                )
            )
            queue.task_done()

    prod_task = asyncio.create_task(producer())
    cons_task = asyncio.create_task(consumer())
    await prod_task
    await queue.put({"stop": True})
    await queue.join()
    await cons_task
    return events


def run_expert(config: PipelineConfig | None = None) -> dict:
    cfg = config or PipelineConfig()
    seed_everything(cfg.seed)

    with measure_latency("ch04_pose_hota_async") as timer:
        # 1) IDF1 & HOTA
        gt_frames = [{0: 1, 1: 2}, {0: 1, 1: 2}, {0: 1, 1: 2}, {0: 1, 1: 2}]
        pred_frames = [{0: 10, 1: 20}, {0: 10, 1: 20}, {0: 10}, {0: 10, 1: 20}]
        mot_scores = compute_idf1_and_hota(gt_frames, pred_frames)

        # 2) Cross-Camera Re-ID
        embs = np.random.randn(2, 16).astype(np.float32)
        cam_a = [{"id": "A1", "ts": 1.0, "embedding": embs[0]}, {"id": "A2", "ts": 1.1, "embedding": embs[1]}]
        cam_b = [
            {"id": "B9", "ts": 1.08, "embedding": embs[0] + np.random.normal(0, 0.05, 16)},
            {"id": "B4", "ts": 1.2, "embedding": embs[1] + np.random.normal(0, 0.05, 16)},
            {"id": "B_stale", "ts": 3.5, "embedding": embs[0]},  # sync window 밖
        ]
        reid_matches = cross_camera_reid(cam_a, cam_b, max_dt_sec=cfg.sync_window_sec)

        # 3) Async 프레임 샘플링 큐 + JSON 로그 직렬화 검증
        events = asyncio.run(_run_async_sampling_pipeline(cfg))
        event_logs_json = [json.dumps(asdict(ev), ensure_ascii=False) for ev in events]
        fall_events = sum(1 for ev in events if ev.action == "fall")

    return {
        "mode": "expert",
        "metrics": mot_scores,
        "cross_camera_matches": reid_matches,
        "sampled_events_count": len(events),
        "fall_events_detected": fall_events,
        "sample_event_json": event_logs_json[-1] if event_logs_json else "",
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch04 Expert Report", run_expert())

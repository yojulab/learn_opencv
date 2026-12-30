"""Ch04 Expert: 포즈 낙상/침입 감지, 시공간 어텐션 요약, IDF1/HOTA, Cross-Camera Re-ID & 비동기 JSONL 로거."""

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
from pydantic import BaseModel, Field

from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import OUTPUT_DIR, load_worker_keypoints_seq


class PipelineConfig(BaseModel):
    frame_stride: int = Field(default=1, ge=1, le=10)
    queue_maxsize: int = Field(default=8, ge=1, le=64)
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
    attention_weight: float


def compute_idf1_and_hota(
    gt_frames: list[dict[int, int]],
    pred_frames: list[dict[int, int]],
) -> dict[str, float]:
    """단순화된 매칭 ID 로그({entity_id: track_or_gt_id})로부터 IDF1과 HOTA를 계산합니다."""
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
        ea = np.asarray(ra["embedding"], dtype=np.float32)
        ea = ea / (float(np.linalg.norm(ea)) + 1e-8)
        best_sim, best_rb = -1.0, None
        for rb in cam_b_records:
            if abs(ra["ts"] - rb["ts"]) > max_dt_sec:
                continue
            eb = np.asarray(rb["embedding"], dtype=np.float32)
            eb = eb / (float(np.linalg.norm(eb)) + 1e-8)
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


def detect_pose_action(
    aspect_ratio: float,
    torso_tilt_deg: float,
    drop_velocity: float,
    in_restricted_zone: bool = False,
) -> tuple[str, float]:
    """종횡비, 몸통 기울기, 수직 하강 속도를 결합한 낙상/침입 판정."""
    score = (
        0.35 * min(1.0, aspect_ratio / 1.8)
        + 0.40 * min(1.0, torso_tilt_deg / 75.0)
        + 0.25 * min(1.0, max(0.0, drop_velocity) / 20.0)
    )
    if score >= 0.6:
        action = "fall"
    elif in_restricted_zone:
        action = "intrusion"
    else:
        action = "walk"
    return action, round(float(score), 4)


def _spatio_temporal_attention_weights(scores: list[float]) -> list[float]:
    """이벤트 위험도에 기반한 정규화 시공간 어텐션 가중치 계산."""
    arr = np.asarray(scores, dtype=np.float64)
    shifted = arr * 4.0 - np.max(arr * 4.0)
    exp = np.exp(shifted)
    weights = exp / np.sum(exp)
    return [round(float(w), 5) for w in weights]


async def _run_async_pose_pipeline(
    sequence: list[dict],
    restricted_zone: list[list[float]],
    cfg: PipelineConfig,
) -> list[PoseEvent]:
    """asyncio.Queue 기반 포즈 이벤트 처리 및 어텐션 요약 파이프라인."""
    queue: asyncio.Queue[dict] = asyncio.Queue(maxsize=cfg.queue_maxsize)
    raw_events: list[tuple[dict, str, float]] = []

    async def producer() -> None:
        for item in sequence:
            if item["frame_idx"] % cfg.frame_stride != 0:
                continue
            await queue.put(item)

    async def consumer() -> None:
        while True:
            item = await queue.get()
            if item.get("stop"):
                queue.task_done()
                break
            box = item["box"]
            cx, cy = 0.5 * (box[0] + box[2]), 0.5 * (box[1] + box[3])
            in_zone = _point_in_zone((cx, cy), restricted_zone)
            action, score = detect_pose_action(
                item["aspect_ratio"],
                item["torso_tilt_deg"],
                item["drop_velocity"],
                in_restricted_zone=in_zone,
            )
            raw_events.append((item, action, score))
            queue.task_done()

    prod_task = asyncio.create_task(producer())
    cons_task = asyncio.create_task(consumer())
    await prod_task
    await queue.put({"stop": True})
    await queue.join()
    await cons_task

    attn_w = _spatio_temporal_attention_weights([s for _, _, s in raw_events])
    events: list[PoseEvent] = []
    for (item, action, score), w in zip(raw_events, attn_w):
        events.append(
            PoseEvent(
                camera_id="cam-01",
                frame_idx=int(item["frame_idx"]),
                timestamp_sec=float(item["timestamp_sec"]),
                global_id=int(item["global_id"]),
                action=action,
                fall_score=score,
                attention_weight=w,
            )
        )
    return events


def run_expert(config: PipelineConfig | None = None) -> dict:
    cfg = config or PipelineConfig()
    seed_everything(cfg.seed)
    data = load_worker_keypoints_seq()

    with measure_latency("ch04_pose_hota_async") as timer:
        # 1) IDF1 & HOTA
        gt_frames = [{int(k): int(v) for k, v in m.items()} for m in data["gt_id_frames"]]
        pred_frames = [{int(k): int(v) for k, v in m.items()} for m in data["pred_id_frames"]]
        mot_scores = compute_idf1_and_hota(gt_frames, pred_frames)

        # 2) Cross-Camera Re-ID
        reid_matches = cross_camera_reid(
            data["cam_a_log"],
            data["cam_b_log"],
            max_dt_sec=cfg.sync_window_sec,
        )

        # 3) Async 포즈 이벤트 큐 + JSONL 저장
        events = asyncio.run(_run_async_pose_pipeline(data["sequence"], data["restricted_zone"], cfg))
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = OUTPUT_DIR / "ch04_tracking_events.jsonl"
        lines = [json.dumps(asdict(ev), ensure_ascii=False) for ev in events]
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        action_counts: dict[str, int] = {}
        for ev in events:
            action_counts[ev.action] = action_counts.get(ev.action, 0) + 1
        top_event = max(events, key=lambda e: e.attention_weight)

    return {
        "mode": "expert",
        "data_source": "data/poses/worker_keypoints_seq.json",
        "metrics": mot_scores,
        "cross_camera_matches": reid_matches,
        "sampled_events_count": len(events),
        "action_counts": action_counts,
        "fall_events_detected": action_counts.get("fall", 0),
        "attention_peak_frame": top_event.frame_idx,
        "output_path": str(out_path.relative_to(_REPO_ROOT)),
        "sample_event_json": lines[-1] if lines else "",
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch04 Expert Report", run_expert())

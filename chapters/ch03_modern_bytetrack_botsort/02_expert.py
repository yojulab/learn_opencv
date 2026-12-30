"""Ch03 Expert: ByteTrack 2단계 연관 + BoT-SORT (Affine CMC + L2 Re-ID 코사인 융합)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from pydantic import BaseModel, Field
from scipy.optimize import linear_sum_assignment

from shared.env_config import measure_latency, print_report, seed_everything


class BotSortConfig(BaseModel):
    high_thresh: float = Field(default=0.55, gt=0.0, lt=1.0)
    low_thresh: float = Field(default=0.15, gt=0.0, lt=1.0)
    reid_weight: float = Field(default=0.4, ge=0.0, le=1.0)
    match_cost_thresh: float = Field(default=0.75, gt=0.0, le=1.0)
    seed: int = Field(default=42)


@dataclass
class TrackState:
    track_id: int
    box: np.ndarray
    embedding: np.ndarray


def iou_batch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)), dtype=np.float32)
    xx1 = np.maximum(a[:, None, 0], b[None, :, 0])
    yy1 = np.maximum(a[:, None, 1], b[None, :, 1])
    xx2 = np.minimum(a[:, None, 2], b[None, :, 2])
    yy2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
    area_a = np.maximum(0.0, (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]))[:, None]
    area_b = np.maximum(0.0, (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]))[None, :]
    union = area_a + area_b - inter
    return np.where(union > 0, inter / union, 0.0).astype(np.float32)


def l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=-1, keepdims=True)
    return np.where(norms > 1e-8, vecs / norms, 0.0)


def apply_affine_cmc(boxes: np.ndarray, affine_2x3: np.ndarray) -> np.ndarray:
    """2x3 아핀 변환 행렬을 바운딩 박스 양 끝점에 적용하여 카메라 모션을 보정합니다."""
    if len(boxes) == 0:
        return boxes.copy()
    p1 = np.hstack([boxes[:, :2], np.ones((len(boxes), 1))]) @ affine_2x3.T
    p2 = np.hstack([boxes[:, 2:], np.ones((len(boxes), 1))]) @ affine_2x3.T
    return np.hstack([np.minimum(p1, p2), np.maximum(p1, p2)]).astype(np.float32)


def fused_cost_matrix(
    track_boxes: np.ndarray,
    track_embs: np.ndarray,
    det_boxes: np.ndarray,
    det_embs: np.ndarray,
    reid_weight: float,
) -> np.ndarray:
    iou_cost = 1.0 - iou_batch(track_boxes, det_boxes)
    sim = l2_normalize(track_embs) @ l2_normalize(det_embs).T
    cos_cost = 0.5 * (1.0 - np.clip(sim, -1.0, 1.0))
    return ((1.0 - reid_weight) * iou_cost + reid_weight * cos_cost).astype(np.float32)


def _match_stage(cost: np.ndarray, thresh: float) -> tuple[list[tuple[int, int]], list[int]]:
    if cost.size == 0:
        return [], list(range(cost.shape[0]))
    rows, cols = linear_sum_assignment(cost)
    matched: list[tuple[int, int]] = []
    matched_r: set[int] = set()
    for r, c in zip(rows, cols):
        if cost[r, c] <= thresh:
            matched.append((int(r), int(c)))
            matched_r.add(int(r))
    unmatched_r = [i for i in range(cost.shape[0]) if i not in matched_r]
    return matched, unmatched_r


def run_expert(config: BotSortConfig | None = None) -> dict:
    cfg = config or BotSortConfig()
    seed_everything(cfg.seed)

    with measure_latency("ch03_bytetrack_botsort") as timer:
        # 4개의 트랙(고유 Re-ID 임베딩 보유)
        base_embs = l2_normalize(np.random.randn(4, 16).astype(np.float32))
        tracks = [
            TrackState(1, np.array([10, 10, 26, 26], np.float32), base_embs[0]),
            TrackState(2, np.array([40, 20, 56, 36], np.float32), base_embs[1]),
            TrackState(3, np.array([70, 50, 86, 66], np.float32), base_embs[2]),
            TrackState(4, np.array([20, 65, 36, 81], np.float32), base_embs[3]),
        ]
        # 급격한 카메라 패닝 (dx=+12, dy=-4)
        affine = np.array([[1.0, 0.0, 12.0], [0.0, 1.0, -4.0]], dtype=np.float32)

        raw_track_boxes = np.array([t.box for t in tracks], dtype=np.float32)
        cmc_track_boxes = apply_affine_cmc(raw_track_boxes, affine)
        track_embs = np.array([t.embedding for t in tracks], dtype=np.float32)

        # 검출: 트랙 1,2는 high-conf / 트랙 3,4는 가려짐으로 low-conf
        det_boxes = cmc_track_boxes + np.random.normal(0, 0.8, cmc_track_boxes.shape).astype(np.float32)
        det_embs = l2_normalize(base_embs + np.random.normal(0, 0.08, base_embs.shape).astype(np.float32))
        det_confs = np.array([0.92, 0.85, 0.32, 0.28], dtype=np.float32)

        # CMC 미적용 IoU vs 적용 IoU 비교
        mean_iou_no_cmc = float(np.mean(np.diag(iou_batch(raw_track_boxes, det_boxes))))
        mean_iou_with_cmc = float(np.mean(np.diag(iou_batch(cmc_track_boxes, det_boxes))))

        # 1단계: 고신뢰도 매칭 (BoT-SORT 융합 비용)
        high_idx = np.where(det_confs >= cfg.high_thresh)[0]
        low_idx = np.where((det_confs >= cfg.low_thresh) & (det_confs < cfg.high_thresh))[0]

        cost_s1 = fused_cost_matrix(cmc_track_boxes, track_embs, det_boxes[high_idx], det_embs[high_idx], cfg.reid_weight)
        matched_s1, unmatched_idx = _match_stage(cost_s1, cfg.match_cost_thresh)

        # 2단계: 저신뢰도 매칭으로 가려진 트랙 복구
        matched_s2: list[tuple[int, int]] = []
        if unmatched_idx and len(low_idx) > 0:
            sub_boxes = cmc_track_boxes[unmatched_idx]
            sub_embs = track_embs[unmatched_idx]
            cost_s2 = fused_cost_matrix(sub_boxes, sub_embs, det_boxes[low_idx], det_embs[low_idx], cfg.reid_weight)
            matched_s2, _ = _match_stage(cost_s2, cfg.match_cost_thresh)

        total_recovered = len(matched_s1) + len(matched_s2)

    return {
        "mode": "expert",
        "mean_iou_no_cmc": round(mean_iou_no_cmc, 4),
        "mean_iou_with_cmc": round(mean_iou_with_cmc, 4),
        "stage1_matched": len(matched_s1),
        "stage2_recovered": len(matched_s2),
        "recovery_rate": round(total_recovered / len(tracks), 4),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch03 Expert Report", run_expert())

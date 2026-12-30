"""Ch01 Expert: 적응형 가우시안 배경 차분, Lucas-Kanade 광학 흐름, 칼만 필터 + Hungarian SORT."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from pydantic import BaseModel, Field
from scipy.optimize import linear_sum_assignment

from shared.env_config import measure_latency, print_report, seed_everything


class TrackerConfig(BaseModel):
    """SORT 트래커 설정 스키마."""

    num_frames: int = Field(default=30, ge=5, le=200)
    frame_size: int = Field(default=96, ge=48, le=256)
    bg_alpha: float = Field(default=0.04, gt=0.0, lt=1.0)
    bg_k: float = Field(default=3.0, gt=0.5)
    iou_threshold: float = Field(default=0.2, ge=0.0, le=1.0)
    max_age: int = Field(default=3, ge=1, le=20)
    seed: int = Field(default=42)


def iou_batch(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    """두 바운딩 박스 집합 간 IoU 행렬(M x N)을 계산합니다."""
    if len(boxes_a) == 0 or len(boxes_b) == 0:
        return np.zeros((len(boxes_a), len(boxes_b)), dtype=np.float32)
    xx1 = np.maximum(boxes_a[:, None, 0], boxes_b[None, :, 0])
    yy1 = np.maximum(boxes_a[:, None, 1], boxes_b[None, :, 1])
    xx2 = np.minimum(boxes_a[:, None, 2], boxes_b[None, :, 2])
    yy2 = np.minimum(boxes_a[:, None, 3], boxes_b[None, :, 3])
    w = np.maximum(0.0, xx2 - xx1)
    h = np.maximum(0.0, yy2 - yy1)
    inter = w * h
    area_a = np.maximum(0.0, (boxes_a[:, 2] - boxes_a[:, 0]) * (boxes_a[:, 3] - boxes_a[:, 1]))[:, None]
    area_b = np.maximum(0.0, (boxes_b[:, 2] - boxes_b[:, 0]) * (boxes_b[:, 3] - boxes_b[:, 1]))[None, :]
    union = area_a + area_b - inter
    return np.where(union > 0, inter / union, 0.0).astype(np.float32)


def lucas_kanade_shift(prev: np.ndarray, curr: np.ndarray, reg: float = 1e-3) -> tuple[float, float]:
    """전역/패치 기반 Lucas-Kanade 광학 흐름 변위(dx, dy)를 추정합니다."""
    ix = np.zeros_like(prev)
    iy = np.zeros_like(prev)
    ix[:, 1:-1] = (prev[:, 2:] - prev[:, :-2]) * 0.5
    iy[1:-1, :] = (prev[2:, :] - prev[:-2, :]) * 0.5
    it = curr - prev

    a11 = float(np.sum(ix * ix)) + reg
    a22 = float(np.sum(iy * iy)) + reg
    a12 = float(np.sum(ix * iy))
    b1 = -float(np.sum(ix * it))
    b2 = -float(np.sum(iy * it))
    mat = np.array([[a11, a12], [a12, a22]], dtype=np.float64)
    vec = np.array([b1, b2], dtype=np.float64)
    try:
        dx, dy = np.linalg.solve(mat, vec)
        return float(dx), float(dy)
    except np.linalg.LinAlgError:
        return 0.0, 0.0


@dataclass
class KalmanBoxTrack:
    """등속 선형 칼만 필터 기반 단일 객체 트랙 (cx, cy, vx, vy, w, h)."""

    track_id: int
    box: np.ndarray
    age: int = 0
    hits: int = 1
    time_since_update: int = 0
    state: np.ndarray = field(init=False)
    cov: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        cx = 0.5 * (self.box[0] + self.box[2])
        cy = 0.5 * (self.box[1] + self.box[3])
        bw = max(1.0, self.box[2] - self.box[0])
        bh = max(1.0, self.box[3] - self.box[1])
        self.state = np.array([cx, cy, 0.0, 0.0, bw, bh], dtype=np.float64)
        self.cov = np.diag([10.0, 10.0, 25.0, 25.0, 10.0, 10.0])

    def predict(self) -> np.ndarray:
        f_mat = np.eye(6, dtype=np.float64)
        f_mat[0, 2] = 1.0
        f_mat[1, 3] = 1.0
        q_mat = np.diag([0.5, 0.5, 2.0, 2.0, 0.5, 0.5])
        self.state = f_mat @ self.state
        self.cov = f_mat @ self.cov @ f_mat.T + q_mat
        self.age += 1
        self.time_since_update += 1
        return self.to_box()

    def update(self, det_box: np.ndarray) -> None:
        h_mat = np.array(
            [
                [1, 0, 0, 0, 0, 0],
                [0, 1, 0, 0, 0, 0],
                [0, 0, 0, 0, 1, 0],
                [0, 0, 0, 0, 0, 1],
            ],
            dtype=np.float64,
        )
        r_mat = np.diag([2.0, 2.0, 4.0, 4.0])
        z = np.array(
            [
                0.5 * (det_box[0] + det_box[2]),
                0.5 * (det_box[1] + det_box[3]),
                max(1.0, det_box[2] - det_box[0]),
                max(1.0, det_box[3] - det_box[1]),
            ],
            dtype=np.float64,
        )
        y = z - h_mat @ self.state
        s = h_mat @ self.cov @ h_mat.T + r_mat
        k_gain = self.cov @ h_mat.T @ np.linalg.inv(s)
        self.state = self.state + k_gain @ y
        self.cov = (np.eye(6) - k_gain @ h_mat) @ self.cov
        self.hits += 1
        self.time_since_update = 0

    def to_box(self) -> np.ndarray:
        cx, cy, _, _, bw, bh = self.state
        return np.array([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], dtype=np.float32)


def run_expert(config: TrackerConfig | None = None) -> dict:
    """적응형 가우시안 배경 차분 + LK 광학 흐름 + Kalman/Hungarian SORT 실행."""
    cfg = config or TrackerConfig()
    seed_everything(cfg.seed)
    n, s = cfg.num_frames, cfg.frame_size
    bg_mean = np.full((s, s), 40.0, dtype=np.float32)
    bg_var = np.full((s, s), 4.0, dtype=np.float32)
    tracks: list[KalmanBoxTrack] = []
    next_id = 1
    prev_frame = None
    lk_errors: list[float] = []
    iou_scores: list[float] = []
    total_matches = 0
    bg_recalls: list[float] = []

    with measure_latency("ch01_sort_pipeline") as timer:
        for t in range(n):
            frame = np.full((s, s), 40.0, dtype=np.float32) + np.random.normal(0, 1.0, (s, s)).astype(np.float32)
            gt_boxes = np.array(
                [
                    [8 + t * 1.8, 15 + t * 0.8, 22 + t * 1.8, 29 + t * 0.8],
                    [68 - t * 1.5, 58 - t * 0.7, 82 - t * 1.5, 72 - t * 0.7],
                ],
                dtype=np.float32,
            )
            gt_mask = np.zeros((s, s), dtype=bool)
            for bx in gt_boxes:
                x1, y1, x2, y2 = np.clip(bx.astype(int), 0, s)
                frame[y1:y2, x1:x2] = 210.0
                gt_mask[y1:y2, x1:x2] = True

            # 적응형 가우시안 배경 차분 (선택적 배경 업데이트로 전경 흡수 방지)
            diff = frame - bg_mean
            fg_mask = np.abs(diff) > (cfg.bg_k * np.sqrt(bg_var + 1e-4))
            bg_recalls.append(float(np.sum(fg_mask & gt_mask) / max(1, np.sum(gt_mask))))
            bg_update = ~fg_mask
            bg_mean[bg_update] = (1.0 - cfg.bg_alpha) * bg_mean[bg_update] + cfg.bg_alpha * frame[bg_update]
            bg_var[bg_update] = (1.0 - cfg.bg_alpha) * bg_var[bg_update] + cfg.bg_alpha * (diff[bg_update] ** 2)

            # 단일 객체 패치 기반 Lucas-Kanade 변위 검증 (true shift = (1.8, 0.8))
            if prev_frame is not None:
                dx, dy = lucas_kanade_shift(prev_frame[:48, :48], frame[:48, :48])
                lk_errors.append(float(np.hypot(dx - 1.8, dy - 0.8)))
            prev_frame = frame

            dets = gt_boxes + np.random.normal(0, 0.5, gt_boxes.shape).astype(np.float32)
            pred_boxes = np.array([tr.predict() for tr in tracks], dtype=np.float32) if tracks else np.empty((0, 4), dtype=np.float32)
            iou_mat = iou_batch(pred_boxes, dets)

            matched_det: set[int] = set()
            if iou_mat.size > 0:
                row_ind, col_ind = linear_sum_assignment(1.0 - iou_mat)
                for r, c in zip(row_ind, col_ind):
                    if iou_mat[r, c] >= cfg.iou_threshold:
                        tracks[r].update(dets[c])
                        matched_det.add(int(c))
                        total_matches += 1
                        iou_scores.append(float(iou_mat[r, c]))

            for c in range(len(dets)):
                if c not in matched_det:
                    tracks.append(KalmanBoxTrack(track_id=next_id, box=dets[c]))
                    next_id += 1
            tracks = [tr for tr in tracks if tr.time_since_update <= cfg.max_age]

    return {
        "mode": "expert",
        "num_frames": n,
        "total_ids_created": next_id - 1,
        "active_tracks_end": len(tracks),
        "total_matches": total_matches,
        "mean_iou": round(float(np.mean(iou_scores)) if iou_scores else 0.0, 4),
        "mean_bg_recall": round(float(np.mean(bg_recalls)), 4),
        "mean_lk_error_px": round(float(np.mean(lk_errors)) if lk_errors else 0.0, 4),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch01 Expert Report", run_expert())

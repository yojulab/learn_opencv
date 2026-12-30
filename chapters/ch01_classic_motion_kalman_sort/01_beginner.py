"""Ch01 Beginner: 오프라인 시퀀스 적응형 배경 차분 & 단순 IoU 기반 객체 추적."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.env_config import print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames


def box_iou(a: np.ndarray, b: np.ndarray) -> float:
    """두 바운딩 박스 [x1, y1, x2, y2]의 IoU를 계산합니다."""
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def run_beginner() -> dict:
    """디스크의 conveyor_mot_frames.npz 시퀀스에서 배경 차분과 단순 IoU 추적을 수행합니다."""
    seed_everything(42)
    seq = load_conveyor_mot_frames()
    frames_rgb = seq["frames"]
    frames_gray = frames_rgb.mean(axis=-1).astype(np.float32)
    bg_model = seq["bg_gray"].astype(np.float32).copy()

    alpha, threshold = 0.04, 18.0
    prev_box = None
    matched_steps = 0
    fg_pixels_history: list[int] = []

    for frame in frames_gray:
        diff = np.abs(frame - bg_model)
        mask = diff > threshold
        fg_pixels_history.append(int(mask.sum()))
        bg_update = ~mask
        bg_model[bg_update] = (1.0 - alpha) * bg_model[bg_update] + alpha * frame[bg_update]

        ys, xs = np.where(mask)
        if len(xs) > 0:
            cur_box = np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], dtype=np.float32)
            if prev_box is not None and box_iou(prev_box, cur_box) > 0.2:
                matched_steps += 1
            prev_box = cur_box

    num_frames = int(frames_gray.shape[0])
    return {
        "mode": "beginner",
        "data_source": "data/sequences/conveyor_mot_frames.npz",
        "num_frames": num_frames,
        "mean_fg_pixels": round(float(np.mean(fg_pixels_history)), 2),
        "matched_steps": matched_steps,
        "match_ratio": round(matched_steps / max(1, num_frames - 1), 3),
    }


if __name__ == "__main__":
    print_report("Ch01 Beginner Report", run_beginner())

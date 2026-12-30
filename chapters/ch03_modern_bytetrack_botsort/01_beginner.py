"""Ch03 Beginner: ByteTrack 2단계 연관 (고신뢰도 1차 + 저신뢰도 2차 복구)."""

from __future__ import annotations

import numpy as np

from shared.env_config import print_report


def iou(a: np.ndarray, b: np.ndarray) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def run_beginner() -> dict:
    tracks = {1: np.array([10, 10, 30, 30], float), 2: np.array([50, 50, 70, 70], float)}
    detections = [
        {"box": np.array([11, 11, 31, 31], float), "conf": 0.88},  # Track 1 high-conf
        {"box": np.array([51, 49, 71, 69], float), "conf": 0.25},  # Track 2 occluded low-conf
    ]
    high_thresh, iou_thresh = 0.5, 0.3

    high_dets = [d for d in detections if d["conf"] >= high_thresh]
    low_dets = [d for d in detections if 0.1 <= d["conf"] < high_thresh]

    matched_stage1: list[int] = []
    unmatched_tracks = list(tracks.keys())
    for tid in list(unmatched_tracks):
        if any(iou(tracks[tid], d["box"]) >= iou_thresh for d in high_dets):
            matched_stage1.append(tid)
            unmatched_tracks.remove(tid)

    recovered_stage2: list[int] = []
    for tid in list(unmatched_tracks):
        if any(iou(tracks[tid], d["box"]) >= iou_thresh for d in low_dets):
            recovered_stage2.append(tid)
            unmatched_tracks.remove(tid)

    return {
        "mode": "beginner",
        "matched_stage1": matched_stage1,
        "recovered_stage2": recovered_stage2,
        "total_maintained": len(matched_stage1) + len(recovered_stage2),
        "remaining_unmatched": len(unmatched_tracks),
    }


if __name__ == "__main__":
    print_report("Ch03 Beginner Report", run_beginner())

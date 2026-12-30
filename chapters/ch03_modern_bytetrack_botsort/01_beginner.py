"""Ch03 Beginner: ByteTrack 2단계 연관 (오프라인 가려짐 프레임 고신뢰도 1차 + 저신뢰도 2차 복구)."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.env_config import print_report
from shared.lecture_data import load_mot_detections_and_gt


def iou(a: np.ndarray, b: np.ndarray) -> float:
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def run_beginner() -> dict:
    mot = load_mot_detections_and_gt()
    # Frame 12: Track 2 is occluded (low-conf detection)
    prev_frame = mot["frames"][11]
    curr_frame = mot["frames"][12]
    tracks = {gt["track_id"]: np.array(gt["box"], dtype=float) for gt in prev_frame["gt_tracks"]}
    detections = [
        {"box": np.array(d["box"], dtype=float), "conf": float(d["conf"])}
        for d in curr_frame["detections"]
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
        "data_source": "data/sequences/mot_detections_and_gt.json",
        "frame_idx": 12,
        "matched_stage1": matched_stage1,
        "recovered_stage2": recovered_stage2,
        "total_maintained": len(matched_stage1) + len(recovered_stage2),
        "remaining_unmatched": len(unmatched_tracks),
    }


if __name__ == "__main__":
    print_report("Ch03 Beginner Report", run_beginner())

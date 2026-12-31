"""Ch02 Beginner: 오프라인 패치 컬러 히스토그램 유사도 & CCW 가상선 교차 카운팅."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.env_config import print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


def color_histogram(patch: np.ndarray, bins: int = 8) -> np.ndarray:
    """RGB 패치의 정규화된 컬러 히스토그램 벡터를 반환합니다."""
    hists = [np.histogram(patch[:, :, c], bins=bins, range=(0, 256))[0] for c in range(3)]
    vec = np.concatenate(hists).astype(np.float32)
    norm = float(np.linalg.norm(vec))
    return vec / norm if norm > 0 else vec


def ccw(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
) -> bool:
    """두 선분 (p1-p2)와 (q1-q2)의 교차 여부를 CCW로 판정합니다."""
    return (ccw(p1, q1, q2) * ccw(p2, q1, q2) < 0) and (ccw(p1, p2, q1) * ccw(p1, p2, q2) < 0)


def _crop_box(frame: np.ndarray, box: list[float]) -> np.ndarray:
    h, w, _ = frame.shape
    x1, y1 = int(np.clip(np.floor(box[0]), 0, w - 1)), int(np.clip(np.floor(box[1]), 0, h - 1))
    x2, y2 = int(np.clip(np.ceil(box[2]), x1 + 1, w)), int(np.clip(np.ceil(box[3]), y1 + 1, h))
    return frame[y1:y2, x1:x2]


def run_beginner() -> dict:
    seed_everything(42)
    seq = load_conveyor_mot_frames()
    mot = load_mot_detections_and_gt()
    frames = seq["frames"]

    f0_gt = mot["frames"][0]["gt_tracks"]
    f1_gt = mot["frames"][1]["gt_tracks"]
    ha = color_histogram(_crop_box(frames[0], f0_gt[0]["box"]))
    hb = color_histogram(_crop_box(frames[1], f1_gt[0]["box"]))
    hc = color_histogram(_crop_box(frames[0], f0_gt[2]["box"]))
    sim_same = float(np.dot(ha, hb))
    sim_diff = float(np.dot(ha, hc))

    gate = (tuple(mot["virtual_line"][0]), tuple(mot["virtual_line"][1]))
    cross_count = 0
    for tid in (1, 2, 3):
        pts = [tuple(gt["center"]) for fr in mot["frames"] for gt in fr["gt_tracks"] if gt["track_id"] == tid]
        if any(segments_intersect(pts[i], pts[i + 1], gate[0], gate[1]) for i in range(len(pts) - 1)):
            cross_count += 1

    return {
        "mode": "beginner",
        "data_source": "data/sequences/conveyor_mot_frames.npz",
        "sim_same_color": round(sim_same, 4),
        "sim_diff_color": round(sim_diff, 4),
        "line_cross_count": cross_count,
    }


if __name__ == "__main__":
    print_report("Ch02 Beginner Report", run_beginner())

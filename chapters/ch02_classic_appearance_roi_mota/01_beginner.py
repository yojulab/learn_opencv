"""Ch02 Beginner: 컬러 히스토그램 유사도 & CCW 가상선 교차 카운팅."""

from __future__ import annotations

import numpy as np

from shared.env_config import print_report, seed_everything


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


def run_beginner() -> dict:
    seed_everything(42)
    red_a = np.clip(np.random.normal([220, 40, 40], 10, (16, 16, 3)), 0, 255)
    red_b = np.clip(np.random.normal([215, 45, 45], 12, (16, 16, 3)), 0, 255)
    blue = np.clip(np.random.normal([30, 50, 220], 10, (16, 16, 3)), 0, 255)

    ha, hb, hc = color_histogram(red_a), color_histogram(red_b), color_histogram(blue)
    sim_same = float(np.dot(ha, hb))
    sim_diff = float(np.dot(ha, hc))

    gate = ((0.0, 50.0), (100.0, 50.0))
    trajectories = [
        [(20.0, 30.0), (20.0, 70.0)],
        [(60.0, 80.0), (60.0, 20.0)],
        [(80.0, 10.0), (80.0, 40.0)],
    ]
    cross_count = sum(1 for p1, p2 in trajectories if segments_intersect(p1, p2, gate[0], gate[1]))

    return {
        "mode": "beginner",
        "sim_same_color": round(sim_same, 4),
        "sim_diff_color": round(sim_diff, 4),
        "line_cross_count": cross_count,
    }


if __name__ == "__main__":
    print_report("Ch02 Beginner Report", run_beginner())

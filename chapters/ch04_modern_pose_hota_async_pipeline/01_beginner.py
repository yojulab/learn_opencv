"""Ch04 Beginner: 관절 기하학(각도/종횡비) 기반 단순 낙상 감지."""

from __future__ import annotations

import numpy as np

from shared.env_config import print_report


def joint_angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """b를 꼭짓점으로 하는 세 관절점 (a, b, c)의 내각(도)을 계산합니다."""
    v1 = a - b
    v2 = c - b
    denom = float(np.linalg.norm(v1) * np.linalg.norm(v2))
    if denom < 1e-8:
        return 0.0
    cos_val = float(np.clip(np.dot(v1, v2) / denom, -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_val)))


def run_beginner() -> dict:
    # 서 있는 자세: 어깨-엉덩이-무릎이 수직에 가깝고 종횡비 < 1
    standing_pts = np.array([[50, 20], [50, 50], [50, 80]], dtype=float)
    standing_box = (40, 15, 60, 85)  # w=20, h=70

    # 낙상 자세: 몸통이 수평에 가깝고 종횡비 > 1.2
    fall_pts = np.array([[20, 60], [50, 62], [80, 60]], dtype=float)
    fall_box = (15, 50, 85, 72)  # w=70, h=22

    def classify(pts: np.ndarray, box: tuple[int, int, int, int]) -> tuple[str, float, float]:
        w, h = box[2] - box[0], box[3] - box[1]
        aspect = w / max(1, h)
        torso_vec = pts[0] - pts[1]
        vertical_angle = abs(float(np.degrees(np.arctan2(abs(torso_vec[0]), abs(torso_vec[1]) + 1e-6))))
        label = "fall" if (aspect > 1.2 and vertical_angle > 45.0) else "standing"
        return label, round(aspect, 3), round(vertical_angle, 2)

    s_label, s_ar, s_ang = classify(standing_pts, standing_box)
    f_label, f_ar, f_ang = classify(fall_pts, fall_box)

    return {
        "mode": "beginner",
        "standing_result": {"label": s_label, "aspect_ratio": s_ar, "tilt_deg": s_ang},
        "fall_result": {"label": f_label, "aspect_ratio": f_ar, "tilt_deg": f_ang},
        "knee_hip_angle_standing": round(joint_angle_deg(*standing_pts), 2),
    }


if __name__ == "__main__":
    print_report("Ch04 Beginner Report", run_beginner())

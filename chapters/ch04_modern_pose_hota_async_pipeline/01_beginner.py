"""Ch04 Beginner: 오프라인 포즈 키포인트(17관절) 기하학 기반 낙상 감지."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.env_config import print_report
from shared.lecture_data import load_worker_keypoints_seq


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
    data = load_worker_keypoints_seq()
    seq = data["sequence"]
    standing_sample = seq[0]
    fall_sample = seq[-1]

    def classify(sample: dict) -> tuple[str, float, float]:
        box = sample["box"]
        kps = np.array(sample["keypoints"], dtype=float)
        shoulder = 0.5 * (kps[5, :2] + kps[6, :2])
        hip = 0.5 * (kps[11, :2] + kps[12, :2])
        w, h = box[2] - box[0], box[3] - box[1]
        aspect = w / max(1e-6, h)
        torso_vec = shoulder - hip
        vertical_angle = abs(float(np.degrees(np.arctan2(abs(torso_vec[0]), abs(torso_vec[1]) + 1e-6))))
        label = "fall" if (aspect > 1.2 and vertical_angle > 45.0) else "standing"
        return label, round(aspect, 3), round(vertical_angle, 2)

    s_label, s_ar, s_ang = classify(standing_sample)
    f_label, f_ar, f_ang = classify(fall_sample)

    kps_s = np.array(standing_sample["keypoints"], dtype=float)
    knee_hip_angle = joint_angle_deg(kps_s[5, :2], kps_s[11, :2], kps_s[13, :2])

    return {
        "mode": "beginner",
        "data_source": "data/poses/worker_keypoints_seq.json",
        "standing_result": {"label": s_label, "aspect_ratio": s_ar, "tilt_deg": s_ang},
        "fall_result": {"label": f_label, "aspect_ratio": f_ar, "tilt_deg": f_ang},
        "knee_hip_angle_standing": round(knee_hip_angle, 2),
    }


if __name__ == "__main__":
    print_report("Ch04 Beginner Report", run_beginner())

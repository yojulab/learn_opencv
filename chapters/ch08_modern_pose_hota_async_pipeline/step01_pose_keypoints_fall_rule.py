"""Ch05 Step 01: COCO 17관절 포즈 기하학(관절 내각·종횡비·몸통 기울기·하강 속도) 기반 walk/intrusion/fall 규칙 판정.

기능 목적:
    `data/poses/worker_keypoints_seq.json`의 COCO 17관절 좌표를 기반으로
    관절 내각(어깨-엉덩이-무릎), 바운딩박스 가로세로비(Aspect Ratio), 몸통 수직 기울기,
    수직 하강 속도 및 제한 구역(Restricted Zone) 침입 여부를 결합해 작업자 행동을 판정합니다.

핵심 수식/원리:
    1. 세 관절점 (A, B, C)의 꼭짓점 B 내각:
       theta = arccos( clip( ((A-B) · (C-B)) / (||A-B|| * ||C-B||), -1, 1 ) )
    2. 몸통 수직 기울기(Torso Tilt):
       shoulder_mid = 0.5 * (kp[5] + kp[6]),   hip_mid = 0.5 * (kp[11] + kp[12])
       tilt_deg = atan2(|dx|, |dy| + ε) * 180 / π
    3. 복합 낙상 위험 점수 (Fall Risk Score):
       S = 0.35 * min(1, AR / 1.8) + 0.40 * min(1, tilt / 75) + 0.25 * min(1, drop_vel / 20)
       S >= 0.6 -> "fall", 제한 구역 내부 -> "intrusion", 그 외 -> "walk"

기존 파일과의 연결점:
    - `01_beginner.py`의 `joint_angle_deg()` 및 `standing`/`fall` 이진 분류를 확장해
      `02_expert.py`의 `detect_pose_action()` 3단계(`walk` -> `intrusion` -> `fall`) 규칙 판정과 연결합니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_worker_keypoints_seq


def joint_angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """꼭짓점 b에서 두 벡터 (a-b), (c-b)가 이루는 관절 내각(도)을 계산합니다."""
    v1 = a - b
    v2 = c - b
    denom = float(np.linalg.norm(v1) * np.linalg.norm(v2))
    if denom < 1e-8:
        return 0.0
    cos_val = float(np.clip(np.dot(v1, v2) / denom, -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_val)))


def point_in_zone(pt: tuple[float, float], polygon: list[list[float]]) -> bool:
    """Ray-Casting 알고리즘으로 작업자 중심점의 제한 구역 내부 여부를 판정합니다."""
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


def classify_worker_pose(sample: dict, restricted_zone: list[list[float]]) -> dict:
    """COCO 17관절 키포인트와 기하 지표를 결합해 walk / intrusion / fall을 판정합니다."""
    kps = np.asarray(sample["keypoints"], dtype=np.float64)
    box = sample["box"]
    w, h = float(box[2] - box[0]), float(box[3] - box[1])
    aspect_ratio = w / max(1e-6, h)

    # [1단계] COCO 17관절 인덱스: 5/6(좌우 어깨), 11/12(좌우 엉덩이), 13/14(좌우 무릎)
    shoulder_mid = 0.5 * (kps[5, :2] + kps[6, :2])
    hip_mid = 0.5 * (kps[11, :2] + kps[12, :2])
    torso_vec = shoulder_mid - hip_mid
    kp_tilt_deg = abs(float(np.degrees(np.arctan2(abs(torso_vec[0]), abs(torso_vec[1]) + 1e-6))))

    # 왼쪽 어깨(5) - 엉덩이(11) - 무릎(13) 관절 내각
    hip_angle_deg = joint_angle_deg(kps[5, :2], kps[11, :2], kps[13, :2])

    # [2단계] 제한 구역 침입 여부 및 하강 속도 결합 위험 점수 계산
    cx, cy = 0.5 * (float(box[0]) + float(box[2])), 0.5 * (float(box[1]) + float(box[3]))
    in_zone = point_in_zone((cx, cy), restricted_zone)
    tilt_deg = max(kp_tilt_deg, float(sample["torso_tilt_deg"]))
    drop_vel = float(sample["drop_velocity"])

    fall_score = (
        0.35 * min(1.0, aspect_ratio / 1.8)
        + 0.40 * min(1.0, tilt_deg / 75.0)
        + 0.25 * min(1.0, max(0.0, drop_vel) / 20.0)
    )
    if fall_score >= 0.6:
        action = "fall"
    elif in_zone:
        action = "intrusion"
    else:
        action = "walk"

    return {
        "frame_idx": int(sample["frame_idx"]),
        "pred_action": action,
        "gt_action": str(sample["action_gt"]),
        "fall_score": round(fall_score, 4),
        "aspect_ratio": round(aspect_ratio, 3),
        "kp_tilt_deg": round(kp_tilt_deg, 2),
        "hip_angle_deg": round(hip_angle_deg, 2),
        "in_restricted_zone": bool(in_zone),
    }


def run_step() -> dict:
    """24프레임 포즈 시퀀스에서 단계별 규칙 분류 정확도와 관절 각도 변화를 검증합니다."""
    seed_everything(42)
    data = load_worker_keypoints_seq()
    seq = data["sequence"]
    restricted_zone = data["restricted_zone"]

    with measure_latency("step01_pose_keypoints_fall_rule") as timer:
        results = [classify_worker_pose(item, restricted_zone) for item in seq]

        action_counts: dict[str, int] = {}
        correct = 0
        walk_angles: list[float] = []
        fall_angles: list[float] = []
        first_intrusion_frame = None
        first_fall_frame = None

        for r in results:
            act = r["pred_action"]
            action_counts[act] = action_counts.get(act, 0) + 1
            if act == r["gt_action"]:
                correct += 1
            if act == "walk":
                walk_angles.append(r["hip_angle_deg"])
            elif act == "fall":
                fall_angles.append(r["hip_angle_deg"])
            if act == "intrusion" and first_intrusion_frame is None:
                first_intrusion_frame = r["frame_idx"]
            if act == "fall" and first_fall_frame is None:
                first_fall_frame = r["frame_idx"]

        # [3단계] COCO 17관절 스켈레톤(Walk vs Fall), 낙상 위험 점수 추이 및 엉덩이 관절 각도 시각화
        def _render_pose(sample: dict, res_item: dict) -> np.ndarray:
            scale = 2
            canvas = Image.new("RGB", (200, 200), color=(22, 26, 34))
            draw = ImageDraw.Draw(canvas)
            draw.polygon([(p[0] * scale, p[1] * scale) for p in restricted_zone], outline=(60, 200, 240), width=2)
            box = [float(v) * scale for v in sample["box"]]
            act_col = {"walk": (55, 220, 115), "intrusion": (255, 195, 45), "fall": (255, 70, 70)}.get(
                res_item["pred_action"], (220, 220, 220)
            )
            draw.rectangle(box, outline=act_col, width=2)
            kps = np.asarray(sample["keypoints"], dtype=np.float64) * scale
            bones = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16), (0, 5), (0, 6)]
            for a_i, b_i in bones:
                draw.line([(float(kps[a_i, 0]), float(kps[a_i, 1])), (float(kps[b_i, 0]), float(kps[b_i, 1]))], fill=(180, 210, 255), width=2)
            for kp in kps:
                draw.ellipse([float(kp[0]) - 2, float(kp[1]) - 2, float(kp[0]) + 2, float(kp[1]) + 2], fill=act_col)
            draw.text((6, 6), f"f={res_item['frame_idx']} {res_item['pred_action']} ({res_item['fall_score']:.2f})", fill=act_col)
            return np.asarray(canvas, dtype=np.uint8)

        walk_idx = next((i for i, r in enumerate(results) if r["pred_action"] == "walk"), 0)
        fall_idx = next((i for i, r in enumerate(results) if r["pred_action"] == "fall"), len(results) - 1)
        mean_walk_ang = round(float(np.mean(walk_angles)) if walk_angles else 0.0, 2)
        mean_fall_ang = round(float(np.mean(fall_angles)) if fall_angles else 0.0, 2)

        out_path = plot_and_show_panels(
            [
                {"title": "Pose Skeleton (Walk)", "image": _render_pose(seq[walk_idx], results[walk_idx])},
                {"title": "Pose Skeleton (Fall)", "image": _render_pose(seq[fall_idx], results[fall_idx])},
                {"title": "Fall Risk Score / Frame", "y": [r["fall_score"] for r in results], "kind": "line"},
                {"title": "Hip Angle (Walk vs Fall)", "y": [mean_walk_ang, mean_fall_ang], "x": ["Walk", "Fall"], "kind": "bar"},
            ],
            "ch08_step01_pose_fall_rule.png",
            suptitle="Ch08 Step01: COCO-17 Pose & Fall Risk Rule",
        )

    return {
        "step": "step01",
        "feature": "pose_keypoints_fall_rule",
        "num_frames": len(results),
        "action_counts": action_counts,
        "gt_accuracy": round(correct / max(1, len(results)), 4),
        "mean_hip_angle_walk": mean_walk_ang,
        "mean_hip_angle_fall": mean_fall_ang,
        "first_intrusion_frame": first_intrusion_frame,
        "first_fall_frame": first_fall_frame,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch05 Step01: Pose Keypoints Fall & Intrusion Rule", run_step())

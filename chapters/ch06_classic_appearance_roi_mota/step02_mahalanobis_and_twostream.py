"""Ch03 Step 02: 제곱 마할라노비스 거리 이상치 게이팅 & Two-Stream 고전 행동 분류.

기능 목적:
    1) 상태 잔차(위치·속도 오차)의 불확실성 공분산 행렬을 반영한 제곱 마할라노비스 거리로
       정상 관측과 클러터/이상치(Outlier)를 통계적으로 분리(Gating)합니다.
    2) 공간 스트림(패치 밝기 표준편차 + 에지 밀도)과 모션 스트림(프레임 간 속도)을 결합해
       고전적인 Two-Stream 행동 상태(`idle`, `moving`, `fast_convey`)를 분류합니다.

핵심 수식/원리:
    1. 제곱 마할라노비스 거리 (Squared Mahalanobis Distance):
       d_M^2(Δ) = Δ^T (Σ + εI)^(-1) Δ
       4자유도(x, y, vx, vy) 카이제곱 분포 95% 임계값 χ^2_{df=4, 0.95} = 9.488
       (단순 유클리드 거리와 달리 변수별 분산 차이와 상관관계를 정규화하여 게이팅)
    2. Two-Stream 결합 분류:
       - Spatial Stream: S = std(I_gray) + 0.5 * mean(|∇I|)
       - Motion Stream:  V = hypot(dx, dy)

기존 파일과의 연결점:
    - `02_expert.py`의 `mahalanobis_sq()` 및 `two_stream_action_classifier()`를 독립 실습으로 분리했습니다.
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
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt

CHI2_DF4_95 = 9.488


def _crop_box(frame: np.ndarray, box: list[float]) -> np.ndarray:
    h, w, _ = frame.shape
    x1 = int(np.clip(np.floor(box[0]), 0, w - 1))
    y1 = int(np.clip(np.floor(box[1]), 0, h - 1))
    x2 = int(np.clip(np.ceil(box[2]), x1 + 1, w))
    y2 = int(np.clip(np.ceil(box[3]), y1 + 1, h))
    return frame[y1:y2, x1:x2]


def mahalanobis_sq(delta: np.ndarray, cov: np.ndarray, eps: float = 1e-4) -> float:
    """특이 행렬 방지를 위한 티호노프 정규화(εI) 포함 제곱 마할라노비스 거리."""
    reg_cov = cov + np.eye(cov.shape[0], dtype=np.float64) * eps
    try:
        inv_cov = np.linalg.inv(reg_cov)
    except np.linalg.LinAlgError:
        inv_cov = np.linalg.pinv(reg_cov)
    return float(delta.T @ inv_cov @ delta)


def two_stream_action_classifier(
    spatial_patch: np.ndarray,
    flow_dx: float,
    flow_dy: float,
) -> tuple[str, float, float]:
    """공간 스트림(텍스처·에지) + 모션 스트림(속도) 기반 고전 행동 분류기."""
    gray = spatial_patch.mean(axis=-1).astype(np.float64)
    spatial_std = float(np.std(gray))
    if gray.shape[0] >= 3 and gray.shape[1] >= 3:
        gx = gray[1:-1, 2:] - gray[1:-1, :-2]
        gy = gray[2:, 1:-1] - gray[:-2, 1:-1]
        edge_mean = float(np.mean(np.hypot(gx, gy)))
    else:
        edge_mean = 0.0
    spatial_energy = spatial_std + 0.1 * edge_mean
    speed = float(np.hypot(flow_dx, flow_dy))

    if speed < 0.8:
        label = "idle"
    elif speed >= 2.2 and spatial_energy >= 5.0:
        label = "fast_convey"
    else:
        label = "moving"
    return label, round(spatial_energy, 3), round(speed, 3)


def run_step() -> dict:
    """마할라노비스 카이제곱 게이팅 검증 및 전 프레임 Two-Stream 행동 분포를 산출합니다."""
    seed_everything(42)
    seq = load_conveyor_mot_frames()
    mot = load_mot_detections_and_gt()
    frames = seq["frames"]
    mot_frames = mot["frames"]

    with measure_latency("step02_mahalanobis_and_twostream") as timer:
        # [1단계] 위치 분산(4.0)과 속도 분산(16.0)이 다른 4차원 상태 공분산 행렬 구성
        cov = np.diag([4.0, 4.0, 16.0, 16.0])
        delta_normal = np.array([1.5, -1.0, 2.0, 1.0], dtype=np.float64)
        delta_outlier = np.array([8.0, 7.0, 10.0, -5.0], dtype=np.float64)
        in_gate_d2 = mahalanobis_sq(delta_normal, cov)
        out_gate_d2 = mahalanobis_sq(delta_outlier, cov)

        # [2단계] 실제 데이터 t=7 프레임의 오검출 클러터(gt_id == -1)와 Track 1 예측 위치 비교
        t6_tr1 = next(gt for gt in mot_frames[6]["gt_tracks"] if gt["track_id"] == 1)
        t7_fp = next(det for det in mot_frames[7]["detections"] if det["gt_id"] == -1)
        fp_cx = 0.5 * (t7_fp["box"][0] + t7_fp["box"][2])
        fp_cy = 0.5 * (t7_fp["box"][1] + t7_fp["box"][3])
        fp_delta = np.array([fp_cx - t6_tr1["center"][0], fp_cy - t6_tr1["center"][1], 0.0, 0.0], dtype=np.float64)
        fp_clutter_d2 = mahalanobis_sq(fp_delta, cov)

        # [3단계] 전 30프레임 객체별 Two-Stream 행동 분류 수행
        action_counts: dict[str, int] = {}
        prev_centers: dict[int, tuple[float, float]] = {}
        speeds: list[float] = []
        spatial_energies: list[float] = []

        for t, f_meta in enumerate(mot_frames):
            frame = frames[t]
            for gt in f_meta["gt_tracks"]:
                tid = gt["track_id"]
                cx, cy = float(gt["center"][0]), float(gt["center"][1])
                dx = cx - prev_centers[tid][0] if tid in prev_centers else 0.0
                dy = cy - prev_centers[tid][1] if tid in prev_centers else 0.0
                prev_centers[tid] = (cx, cy)

                patch = _crop_box(frame, gt["box"])
                action, s_energy, spd = two_stream_action_classifier(patch, dx, dy)
                action_counts[action] = action_counts.get(action, 0) + 1
                spatial_energies.append(s_energy)
                speeds.append(spd)

        # [4단계] 클러터 FP 게이팅 장면, 마할라노비스 거리 비교, Two-Stream 행동 분포 및 속도 추이 시각화
        scale = 2
        pil_gate = Image.fromarray(frames[7]).resize(
            (frames.shape[2] * scale, frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_gate)
        draw.rectangle([float(v) * scale for v in t6_tr1["box"]], outline=(50, 225, 110), width=2)
        draw.rectangle([float(v) * scale for v in t7_fp["box"]], outline=(255, 70, 70), width=2)
        draw.line(
            [(t6_tr1["center"][0] * scale, t6_tr1["center"][1] * scale), (fp_cx * scale, fp_cy * scale)],
            fill=(255, 220, 40),
            width=2,
        )

        out_path = plot_and_show_panels(
            [
                {"title": "Clutter FP Gate (t=7)", "image": np.asarray(pil_gate, dtype=np.uint8)},
                {
                    "title": "Mahalanobis d^2 vs Chi2",
                    "y": [round(in_gate_d2, 2), CHI2_DF4_95, round(out_gate_d2, 2), round(fp_clutter_d2, 2)],
                    "x": ["InGate", "Chi2_95", "Outlier", "FP_Clut"],
                    "kind": "bar",
                },
                {
                    "title": "Two-Stream Actions",
                    "y": [float(action_counts.get(k, 0)) for k in ("idle", "moving", "fast_convey")],
                    "x": ["idle", "moving", "fast"],
                    "kind": "bar",
                },
                {"title": "Motion Speed Trend", "y": speeds[:45], "kind": "line"},
            ],
            "ch06_step02_mahal_twostream.png",
            suptitle="Ch06 Step02: Mahalanobis Gating & Two-Stream Classifier",
        )

    return {
        "step": "step02",
        "feature": "mahalanobis_and_twostream",
        "chi2_threshold_sq": CHI2_DF4_95,
        "in_gate_d2": round(in_gate_d2, 4),
        "out_gate_d2": round(out_gate_d2, 4),
        "in_gate_accepted": bool(in_gate_d2 <= CHI2_DF4_95),
        "out_gate_rejected": bool(out_gate_d2 > CHI2_DF4_95),
        "fp_clutter_d2": round(fp_clutter_d2, 4),
        "fp_clutter_rejected": bool(fp_clutter_d2 > CHI2_DF4_95),
        "action_counts": action_counts,
        "total_classified": sum(action_counts.values()),
        "mean_spatial_energy": round(float(np.mean(spatial_energies)), 3),
        "mean_motion_speed": round(float(np.mean(speeds)), 3),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch03 Step02: Mahalanobis Gating & Two-Stream", run_step())

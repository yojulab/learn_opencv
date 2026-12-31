"""step03: 6차원 등속 선형 칼만 필터(Kalman Filter) predict/update 추적 및 검출 누락(t=14) 관성 예측.

[학습 목표]
- 6차원 상태 벡터 $\\mathbf{x} = [c_x, c_y, v_x, v_y, w, h]^T$와 등속 전이 행렬 $F$를 정의합니다.
- **예측 단계(Predict)**: $\\hat{\\mathbf{x}}_{k|k-1} = F\\hat{\\mathbf{x}}_{k-1|k-1}$, $P_{k|k-1} = F P_{k-1|k-1} F^T + Q$
- **갱신 단계(Update)**: 칼만 이득 $K_k = P_{k|k-1} H^T (H P_{k|k-1} H^T + R)^{-1}$로 관측 $[c_x, c_y, w, h]$를 융합합니다.
- `mot_detections_and_gt.json`에서 Track 2의 검출이 완전히 누락되는 프레임(`t=14`)에 `update` 없이 `predict`만으로 GT 위치를 정확히 관성 예측함을 검증합니다.

[01_beginner.py / 02_expert.py 연결점]
- `02_expert.py`의 `KalmanBoxTrack` 클래스를 분리하여 단일 객체 칼만 필터의 예측-갱신 동작과 누락 프레임 내성을 심층 검증합니다.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw

from shared.cv_backend import backend_name, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


def _box_iou(a: np.ndarray, b: np.ndarray) -> float:
    ix1, iy1 = max(float(a[0]), float(b[0])), max(float(a[1]), float(b[1]))
    ix2, iy2 = min(float(a[2]), float(b[2])), min(float(a[3]), float(b[3]))
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    area_a = max(0.0, float(a[2] - a[0])) * max(0.0, float(a[3] - a[1]))
    area_b = max(0.0, float(b[2] - b[0])) * max(0.0, float(b[3] - b[1]))
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


@dataclass
class KalmanBoxModel:
    """6차원 등속 선형 칼만 필터 (cx, cy, vx, vy, w, h)."""

    init_box: np.ndarray
    state: np.ndarray = field(init=False)
    cov: np.ndarray = field(init=False)
    time_since_update: int = 0

    def __post_init__(self) -> None:
        cx = 0.5 * (self.init_box[0] + self.init_box[2])
        cy = 0.5 * (self.init_box[1] + self.init_box[3])
        bw = max(1.0, self.init_box[2] - self.init_box[0])
        bh = max(1.0, self.init_box[3] - self.init_box[1])
        self.state = np.array([cx, cy, 0.0, 0.0, bw, bh], dtype=np.float64)
        self.cov = np.diag([10.0, 10.0, 25.0, 25.0, 10.0, 10.0])

    def predict(self) -> np.ndarray:
        """등속 모델 전이 행렬 F로 다음 프레임 상태와 공분산을 예측합니다."""
        f_mat = np.eye(6, dtype=np.float64)
        f_mat[0, 2] = 1.0
        f_mat[1, 3] = 1.0
        q_mat = np.diag([0.5, 0.5, 2.0, 2.0, 0.5, 0.5])
        self.state = f_mat @ self.state
        self.cov = f_mat @ self.cov @ f_mat.T + q_mat
        self.time_since_update += 1
        return self.to_box()

    def update(self, det_box: np.ndarray) -> None:
        """검출 박스 [x1, y1, x2, y2]를 관측 벡터 z=[cx, cy, w, h]로 변환해 상태를 보정합니다."""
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
        innovation = z - h_mat @ self.state
        s_mat = h_mat @ self.cov @ h_mat.T + r_mat
        k_gain = self.cov @ h_mat.T @ np.linalg.inv(s_mat)
        self.state = self.state + k_gain @ innovation
        self.cov = (np.eye(6) - k_gain @ h_mat) @ self.cov
        self.time_since_update = 0

    def to_box(self) -> np.ndarray:
        cx, cy, _, _, bw, bh = self.state
        return np.array([cx - bw / 2.0, cy - bh / 2.0, cx + bw / 2.0, cy + bh / 2.0], dtype=np.float32)


def run_step(target_track_id: int = 2, dropout_frame: int = 14) -> dict:
    """Track 2를 칼만 필터로 추적하며 검출 누락 프레임(t=14)에서의 관성 예측 성능을 검증합니다."""
    seed_everything(42)

    with measure_latency("ch02_step03_kalman_filter_motion_model") as timer:
        mot_data = load_mot_detections_and_gt()
        frames = mot_data["frames"]

        # [1단계] t=0에서 Track 2 초기 검출 박스로 칼만 필터 상태 초기화
        init_det = next(d["box"] for d in frames[0]["detections"] if d["gt_id"] == target_track_id)
        kf = KalmanBoxModel(init_box=np.array(init_det, dtype=np.float32))

        ious_all: list[float] = []
        center_errors: list[float] = []
        est_centers: list[tuple[float, float]] = []
        dropout_iou = 0.0
        dropout_center_err = 0.0
        dropout_det_missing = False
        dropout_gt_box = np.array(init_det, dtype=np.float32)
        dropout_pred_box = np.array(init_det, dtype=np.float32)

        # [2단계] t=1..T-1 매 프레임 predict 수행, 검출 존재 시 update, 누락 시 predict만 유지
        for f_meta in frames[1:]:
            t = int(f_meta["frame_idx"])
            pred_box = kf.predict()

            gt_box = np.array(
                next(g["box"] for g in f_meta["gt_tracks"] if g["track_id"] == target_track_id),
                dtype=np.float32,
            )
            matching_dets = [d["box"] for d in f_meta["detections"] if d["gt_id"] == target_track_id]

            if matching_dets:
                kf.update(np.array(matching_dets[0], dtype=np.float32))
            est_box = kf.to_box()

            iou = _box_iou(est_box, gt_box)
            est_cx, est_cy = 0.5 * (est_box[0] + est_box[2]), 0.5 * (est_box[1] + est_box[3])
            gt_cx, gt_cy = 0.5 * (gt_box[0] + gt_box[2]), 0.5 * (gt_box[1] + gt_box[3])
            c_err = float(np.hypot(est_cx - gt_cx, est_cy - gt_cy))

            ious_all.append(iou)
            center_errors.append(c_err)
            est_centers.append((est_cx, est_cy))

            # [3단계] 검출 누락 프레임(t=14)의 순수 관성 예측(predict-only) 오차 기록
            if t == dropout_frame:
                dropout_det_missing = len(matching_dets) == 0
                dropout_iou = _box_iou(pred_box, gt_box)
                dropout_center_err = c_err
                dropout_gt_box = gt_box.copy()
                dropout_pred_box = pred_box.copy()

        # [4단계] 검출 누락 프레임 예측 박스(빨강) vs GT(초록) 및 IoU/중심 오차 추이 시각화
        seq_frames = load_conveyor_mot_frames()["frames"]
        snap_idx = min(dropout_frame, len(seq_frames) - 1)
        scale = 2
        pil_kf = Image.fromarray(seq_frames[snap_idx]).resize(
            (seq_frames.shape[2] * scale, seq_frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_kf)
        if len(est_centers) >= 2:
            draw.line([(cx * scale, cy * scale) for cx, cy in est_centers], fill=(255, 220, 40), width=2)
        draw.rectangle([float(v) * scale for v in dropout_gt_box], outline=(40, 225, 110), width=2)
        draw.rectangle([float(v) * scale for v in dropout_pred_box], outline=(255, 75, 75), width=2)
        draw.text((6, 6), f"t={dropout_frame} IoU={dropout_iou:.2f}", fill=(255, 220, 40))

        out_path = plot_and_show_panels(
            [
                {"title": f"Dropout t={dropout_frame} Predict", "image": np.asarray(pil_kf, dtype=np.uint8)},
                {"title": "KF IoU vs GT", "y": ious_all, "kind": "line"},
                {"title": "Center Error (px)", "y": center_errors, "kind": "line"},
            ],
            "ch05_step03_kalman_model.png",
            suptitle="Ch05 Step03: Kalman Filter Predict-Only Recovery",
        )

    return {
        "step": "step03",
        "feature": "kalman_filter_motion_model",
        "backend": backend_name(),
        "target_track_id": int(target_track_id),
        "dropout_frame": int(dropout_frame),
        "dropout_det_missing": dropout_det_missing,
        "dropout_predict_only_iou": round(dropout_iou, 4),
        "dropout_center_error_px": round(dropout_center_err, 3),
        "mean_track_iou": round(float(np.mean(ious_all)), 4),
        "mean_center_error_px": round(float(np.mean(center_errors)), 3),
        "final_velocity_vx_vy": [round(float(kf.state[2]), 3), round(float(kf.state[3]), 3)],
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step03: Kalman Filter Motion Model", run_step())

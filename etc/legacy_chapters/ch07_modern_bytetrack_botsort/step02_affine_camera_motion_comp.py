"""Ch04 Step 02: Affine Camera Motion Compensation (CMC) 기반 급격한 카메라 패닝 보정.

기능 목적:
    카메라가 급격히 회전하거나 패닝(Panning)하는 프레임(t=10, t=21)에서 이전 프레임의 트랙 박스를
    그대로 사용하면 실제 검출 박스와의 IoU가 급락해 추적이 끊깁니다.
    2×3 아핀 변환 행렬(`affine_2x3`)을 적용해 카메라 글로벌 이동을 보정하는 BoT-SORT CMC 원리를 실습합니다.

핵심 수식/원리:
    1. 아핀 카메라 모션 보정 (Affine CMC):
       p' = A · [x, y, 1]^T,   A ∈ R^(2×3) = [ R | t ]
       바운딩박스 양 꼭짓점 (x1, y1), (x2, y2)에 동차 좌표 변환을 적용한 뒤 min/max로 정규화합니다.
    2. IoU 개선 효과:
       보정 전 IoU(B_{t-1}, B_t) vs 보정 후 IoU(CMC(B_{t-1}), B_t) 비교

기존 파일과의 연결점:
    - `02_expert.py`의 `apply_affine_cmc()` 함수 및 t=10 패닝 검증 로직을 t=10, t=21 및 전체 시퀀스 분석으로 확장했습니다.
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


def iou_batch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """두 박스 집합 (N, 4), (M, 4)의 IoU 행렬 (N, M)을 반환합니다."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)), dtype=np.float32)
    xx1 = np.maximum(a[:, None, 0], b[None, :, 0])
    yy1 = np.maximum(a[:, None, 1], b[None, :, 1])
    xx2 = np.minimum(a[:, None, 2], b[None, :, 2])
    yy2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
    area_a = np.maximum(0.0, (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]))[:, None]
    area_b = np.maximum(0.0, (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]))[None, :]
    union = area_a + area_b - inter
    return np.where(union > 0, inter / union, 0.0).astype(np.float32)


def apply_affine_cmc(boxes: np.ndarray, affine_2x3: np.ndarray) -> np.ndarray:
    """2×3 아핀 행렬을 박스 양 꼭짓점에 적용해 카메라 이동을 보정합니다."""
    if len(boxes) == 0:
        return boxes.copy()
    ones = np.ones((len(boxes), 1), dtype=np.float32)
    p1 = np.hstack([boxes[:, :2], ones]) @ affine_2x3.T
    p2 = np.hstack([boxes[:, 2:], ones]) @ affine_2x3.T
    return np.hstack([np.minimum(p1, p2), np.maximum(p1, p2)]).astype(np.float32)


def _pair_mean_iou(prev_frame: dict, curr_frame: dict, use_cmc: bool) -> float:
    """연속된 두 프레임의 동일 GT ID 박스 간 평균 대각 IoU를 계산합니다."""
    prev_boxes = np.array([gt["box"] for gt in prev_frame["gt_tracks"]], dtype=np.float32)
    curr_boxes = np.array([gt["box"] for gt in curr_frame["gt_tracks"]], dtype=np.float32)
    if use_cmc:
        aff = np.array(curr_frame["affine_2x3"], dtype=np.float32)
        prev_boxes = apply_affine_cmc(prev_boxes, aff)
    return float(np.mean(np.diag(iou_batch(prev_boxes, curr_boxes))))


def run_step() -> dict:
    """급회전/패닝 프레임(t=10, t=21) 및 전체 시퀀스에서 Affine CMC 적용 전후 IoU 개선도를 측정합니다."""
    seed_everything(42)
    mot = load_mot_detections_and_gt()
    mot_frames = mot["frames"]

    with measure_latency("step02_affine_camera_motion_comp") as timer:
        # [1단계] 급격한 카메라 패닝 발생 프레임(t=10, t=21)에서의 CMC 전/후 IoU 비교
        pan10_before = _pair_mean_iou(mot_frames[9], mot_frames[10], use_cmc=False)
        pan10_after = _pair_mean_iou(mot_frames[9], mot_frames[10], use_cmc=True)
        pan21_before = _pair_mean_iou(mot_frames[20], mot_frames[21], use_cmc=False)
        pan21_after = _pair_mean_iou(mot_frames[20], mot_frames[21], use_cmc=True)

        # [2단계] 전체 프레임 전이(t=1..29) 평균 IoU 및 IoU >= 0.3 게이팅 통과율 비교
        before_ious: list[float] = []
        after_ious: list[float] = []
        for t in range(1, len(mot_frames)):
            before_ious.append(_pair_mean_iou(mot_frames[t - 1], mot_frames[t], use_cmc=False))
            after_ious.append(_pair_mean_iou(mot_frames[t - 1], mot_frames[t], use_cmc=True))

        # [3단계] t=10 패닝 프레임에서의 CMC 보정 전후 박스 정렬 및 IoU 추이 시각화
        seq_frames = load_conveyor_mot_frames()["frames"]
        scale = 2
        pil_pan = Image.fromarray(seq_frames[10]).resize(
            (seq_frames.shape[2] * scale, seq_frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_pan)
        prev9_boxes = np.array([gt["box"] for gt in mot_frames[9]["gt_tracks"]], dtype=np.float32)
        cmc9_boxes = apply_affine_cmc(prev9_boxes, np.array(mot_frames[10]["affine_2x3"], dtype=np.float32))
        curr10_boxes = np.array([gt["box"] for gt in mot_frames[10]["gt_tracks"]], dtype=np.float32)
        for b_pre, b_cmc, b_cur in zip(prev9_boxes, cmc9_boxes, curr10_boxes):
            draw.rectangle([float(v) * scale for v in b_pre], outline=(255, 75, 75), width=1)
            draw.rectangle([float(v) * scale for v in b_cmc], outline=(255, 220, 40), width=2)
            draw.rectangle([float(v) * scale for v in b_cur], outline=(50, 225, 110), width=2)

        out_path = plot_and_show_panels(
            [
                {"title": "Pan t=10 Pre/CMC/GT", "image": np.asarray(pil_pan, dtype=np.uint8)},
                {"title": "Frame IoU (No CMC)", "y": before_ious, "kind": "line"},
                {"title": "Frame IoU (With CMC)", "y": after_ious, "kind": "line"},
                {
                    "title": "Pan IoU Gain (t=10,21)",
                    "y": [round(pan10_before, 4), round(pan10_after, 4), round(pan21_before, 4), round(pan21_after, 4)],
                    "x": ["t10_Pre", "t10_CMC", "t21_Pre", "t21_CMC"],
                    "kind": "bar",
                },
            ],
            "ch07_step02_affine_cmc.png",
            suptitle="Ch07 Step02: Affine Camera Motion Compensation",
        )

    return {
        "step": "step02",
        "feature": "affine_camera_motion_comp",
        "pan_frames": [10, 21],
        "pan10_iou_before": round(pan10_before, 4),
        "pan10_iou_after": round(pan10_after, 4),
        "pan21_iou_before": round(pan21_before, 4),
        "pan21_iou_after": round(pan21_after, 4),
        "iou_gain_pan10": round(pan10_after - pan10_before, 4),
        "iou_gain_pan21": round(pan21_after - pan21_before, 4),
        "overall_iou_before": round(float(np.mean(before_ious)), 4),
        "overall_iou_after": round(float(np.mean(after_ious)), 4),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch04 Step02: Affine Camera Motion Compensation", run_step())

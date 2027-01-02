"""step01: 지수이동평균(EMA) 선택적 배경 갱신 기반 적응형 배경 차분(Adaptive Background Subtraction).

[학습 목표]
- 초기 배경 모델 $B_0$과 현재 프레임 $I_t$의 절대 오차 $|I_t - B_{t-1}|$ 및 가우시안 분산($k\\sqrt{\\sigma^2}$) 기반 전경 마스크를 추출합니다.
- 모든 픽셀을 일괄 갱신하지 않고 **배경으로 판정된 픽셀(`~fg_mask`)만** 지수이동평균 $B_t = (1-\\alpha)B_{t-1} + \\alpha I_t$으로 업데이트하여 이동 객체가 배경에 흡수(ghosting)되는 현상을 방지합니다.
- `mot_detections_and_gt.json`의 Ground Truth 박스 마스크와 비교해 전경 재현율(Recall)과 픽셀 수를 정량 평가합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 고정 임계값 EMA 배경 차분과 `02_expert.py`의 분산 적응형 배경 차분 파트를 독립 단계로 분리했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import backend_name, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


def run_step(alpha: float = 0.04, bg_k: float = 3.0) -> dict:
    """conveyor_mot_frames.npz에서 선택적 EMA 배경 갱신 차분으로 전경 마스크를 추출하고 GT와 비교합니다."""
    seed_everything(42)

    with measure_latency("ch02_step01_adaptive_bg_subtraction") as timer:
        # [1단계] 시퀀스 프레임(RGB -> Grayscale float32), 초기 배경 및 GT 메타데이터 로드
        seq = load_conveyor_mot_frames()
        mot_data = load_mot_detections_and_gt()
        frames_gray = seq["frames"].mean(axis=-1).astype(np.float32)
        bg_mean = seq["bg_gray"].astype(np.float32).copy()
        bg_var = np.full_like(bg_mean, 4.0, dtype=np.float32)
        num_frames, height, width = frames_gray.shape

        fg_pixels_per_frame: list[int] = []
        recalls: list[float] = []
        precisions: list[float] = []
        snap_t = min(12, num_frames - 1)
        snap_frame = frames_gray[0]
        snap_bg = bg_mean.copy()
        snap_fg_gt_rgb = np.zeros((height, width, 3), dtype=np.uint8)

        # [2단계] 매 프레임 차분 -> 전경 판정 -> 비전경(배경) 영역만 EMA 갱신
        for t in range(num_frames):
            frame = frames_gray[t]
            diff = frame - bg_mean
            thresh_map = bg_k * np.sqrt(bg_var + 1e-4)
            fg_mask = np.abs(diff) > thresh_map

            # 핵심: 전경(~fg_mask 제외)이 아닌 배경 픽셀만 지수이동평균으로 점진적 갱신
            bg_update = ~fg_mask
            bg_mean[bg_update] = (1.0 - alpha) * bg_mean[bg_update] + alpha * frame[bg_update]
            bg_var[bg_update] = (1.0 - alpha) * bg_var[bg_update] + alpha * (diff[bg_update] ** 2)

            # [3단계] GT 트랙 바운딩 박스 마스크와 정량 비교 (Recall / Precision)
            gt_mask = np.zeros((height, width), dtype=bool)
            for gt in mot_data["frames"][t]["gt_tracks"]:
                x1, y1, x2, y2 = np.clip(np.round(gt["box"]).astype(int), 0, width)
                gt_mask[y1:y2, x1:x2] = True

            if t == snap_t:
                snap_frame = frame.copy()
                snap_bg = bg_mean.copy()
                snap_fg_gt_rgb[..., 0] = fg_mask.astype(np.uint8) * 255
                snap_fg_gt_rgb[..., 1] = gt_mask.astype(np.uint8) * 255

            tp = int(np.sum(fg_mask & gt_mask))
            fg_sum = int(np.sum(fg_mask))
            gt_sum = int(np.sum(gt_mask))
            fg_pixels_per_frame.append(fg_sum)
            recalls.append(float(tp / max(1, gt_sum)))
            precisions.append(float(tp / max(1, fg_sum)))

        # [4단계] 스냅샷 프레임·적응형 배경·전경/GT 비교 마스크·프레임별 재현율 추이 시각화
        out_path = plot_and_show_panels(
            [
                {"title": f"Frame t={snap_t}", "image": snap_frame},
                {"title": "Adaptive BG Model", "image": snap_bg},
                {"title": "FG(R) vs GT(G) Mask", "image": snap_fg_gt_rgb},
                {"title": "BG Sub Recall / Frame", "y": recalls, "kind": "line"},
            ],
            "ch05_step01_bg_subtraction.png",
            suptitle="Ch05 Step01: Adaptive EMA Background Subtraction",
        )

    return {
        "step": "step01",
        "feature": "adaptive_bg_subtraction",
        "backend": backend_name(),
        "num_frames": int(num_frames),
        "alpha": float(alpha),
        "bg_k_sigma": float(bg_k),
        "mean_fg_pixels": round(float(np.mean(fg_pixels_per_frame)), 2),
        "mean_bg_recall": round(float(np.mean(recalls)), 4),
        "mean_bg_precision": round(float(np.mean(precisions)), 4),
        "final_bg_mean_intensity": round(float(bg_mean.mean()), 2),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step01: Adaptive Background Subtraction", run_step())

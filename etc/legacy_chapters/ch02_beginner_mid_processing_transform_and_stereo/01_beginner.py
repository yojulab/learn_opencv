"""ch02 Beginner: 명암비 조절, Otsu/적응형 이진화, 스테레오 시차맵 입문 실습."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from chapters.ch02_beginner_mid_processing_transform_and_stereo.step02_global_otsu_adaptive_threshold import (
    _adaptive_threshold,
    _otsu_threshold,
)
from chapters.ch02_beginner_mid_processing_transform_and_stereo.step04_stereo_disparity_and_qr_detect import (
    _colorize_disparity,
    _compute_stereo_disparity,
)
from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels, show_image
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def _to_gray(rgb: np.ndarray) -> np.ndarray:
    cv2 = get_cv2()
    if cv2 is not None:
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return np.clip(
        np.round(0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]),
        0,
        255,
    ).astype(np.uint8)


def run_beginner() -> dict:
    """입문자 중 단계 핵심: 명암비·이진화·스테레오 시차 계산 및 시각화를 실행합니다."""
    seed_everything(42)
    with measure_latency("ch02_beginner") as timer:
        # 1. contrast.jpg 명암비 강조
        contrast_gray = _to_gray(load_sample_image("contrast.jpg", as_bgr=False))
        contrast_boosted = np.clip(np.round(contrast_gray.astype(np.float32) * 1.6 - 30.0), 0, 255).astype(np.uint8)

        # 2. sudoku.jpg Otsu vs Adaptive Gaussian 이진화
        sudoku_gray = _to_gray(load_sample_image("sudoku.jpg", as_bgr=False))
        otsu_t, th_otsu = _otsu_threshold(sudoku_gray)
        th_adapt = _adaptive_threshold(sudoku_gray, mode="gaussian", block_size=11, c_val=4)

        # 3. Tsukuba 스테레오 시차 계산
        tsukuba_l = _to_gray(load_sample_image("tsukuba_L.png", as_bgr=False))
        tsukuba_r = _to_gray(load_sample_image("Tsukuba_R.png", as_bgr=False))
        disp = _compute_stereo_disparity(tsukuba_l, tsukuba_r, num_disp=16, block_size=15)
        disp_color = _colorize_disparity(disp)

        gui_info = show_image(
            "ch02 Beginner: Adaptive Thresholding",
            th_adapt,
            out_name="ch02_beginner_sudoku_adapt.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": "contrast.jpg Boosted", "image": contrast_boosted},
                {"title": f"sudoku.jpg Otsu (T={otsu_t})", "image": th_otsu},
                {"title": "sudoku.jpg Adaptive Gaussian", "image": th_adapt},
                {"title": "Tsukuba Stereo Disparity", "image": disp_color},
            ],
            out_name="ch02_beginner_summary.png",
            suptitle="ch02 Beginner: Contrast, Thresholding & Stereo Disparity",
        )

    return {
        "mode": "beginner",
        "backend": backend_name(),
        "contrast_std_before_after": [round(float(contrast_gray.std()), 2), round(float(contrast_boosted.std()), 2)],
        "otsu_threshold_sudoku": otsu_t,
        "sudoku_adapt_white_ratio": round(float((th_adapt > 0).mean()), 4),
        "disparity_mean": round(float(disp.mean()), 3),
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 Beginner", run_beginner())

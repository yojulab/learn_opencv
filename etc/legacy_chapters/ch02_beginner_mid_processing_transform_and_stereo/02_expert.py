"""ch02 Expert: Pydantic 설정 기반 히스토그램·적응형 이진화·문서 투시보정·스테레오·QR 검출 통합 파이프라인."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from pydantic import BaseModel, Field

from chapters.ch02_beginner_mid_processing_transform_and_stereo.step01_contrast_and_opencv_histogram import (
    _calc_hist,
    _histogram_equalize,
    _to_gray,
    draw_histo,
)
from chapters.ch02_beginner_mid_processing_transform_and_stereo.step02_global_otsu_adaptive_threshold import (
    _adaptive_threshold,
    _otsu_threshold,
)
from chapters.ch02_beginner_mid_processing_transform_and_stereo.step03_affine_and_document_scanner_warp import (
    _detect_card_corners,
    _resize_rgb,
    _warp_perspective,
)
from chapters.ch02_beginner_mid_processing_transform_and_stereo.step04_stereo_disparity_and_qr_detect import (
    _colorize_disparity,
    _compute_stereo_disparity,
    _detect_qr_region,
)
from shared.cv_backend import backend_name, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


class ProcessingStereoConfig(BaseModel):
    seed: int = 42
    adaptive_block_size: int = Field(default=11, ge=3, le=51)
    adaptive_c: int = Field(default=4, ge=-20, le=30)
    warp_width: int = Field(default=320, ge=128, le=1024)
    warp_height: int = Field(default=420, ge=128, le=1024)
    stereo_num_disparities: int = Field(default=16, ge=16, le=64)
    stereo_block_size: int = Field(default=15, ge=5, le=31)
    out_filename: str = "ch02_expert_overview.png"


def run_expert(config: ProcessingStereoConfig | None = None) -> dict:
    """Pydantic 설정 검증과 함께 ch02 전체 영상처리·기하변환·스테레오/QR 파이프라인을 실행합니다."""
    cfg = config or ProcessingStereoConfig()
    seed_everything(cfg.seed)

    with measure_latency("ch02_expert") as timer:
        # 1. contrast.jpg 평활화 + draw_histo
        contrast_gray = _to_gray(load_sample_image("contrast.jpg", as_bgr=False))
        _, eq_img, eq_mae = _histogram_equalize(contrast_gray)
        eq_histo = draw_histo(_calc_hist(eq_img, bins=32), shape=(200, 256))

        # 2. sudoku.jpg Otsu & Adaptive Gaussian
        sudoku_gray = _to_gray(load_sample_image("sudoku.jpg", as_bgr=False))
        otsu_t, _ = _otsu_threshold(sudoku_gray)
        th_adapt = _adaptive_threshold(
            sudoku_gray,
            mode="gaussian",
            block_size=cfg.adaptive_block_size,
            c_val=cfg.adaptive_c,
        )

        # 3. namecard_01.jpg 4코너 문서 투시 변환 정면 보정
        card = _resize_rgb(load_sample_image("namecard_01.jpg", as_bgr=False), (360, 480))
        corners = _detect_card_corners(card)
        warped_card, _ = _warp_perspective(card, corners, (cfg.warp_width, cfg.warp_height))

        # 4. Tsukuba 스테레오 깊이맵 & qr_01.png QR 코드 검출
        tsukuba_l = _to_gray(load_sample_image("tsukuba_L.png", as_bgr=False))
        tsukuba_r = _to_gray(load_sample_image("Tsukuba_R.png", as_bgr=False))
        disp = _compute_stereo_disparity(
            tsukuba_l,
            tsukuba_r,
            num_disp=cfg.stereo_num_disparities,
            block_size=cfg.stereo_block_size,
        )
        disp_color = _colorize_disparity(disp)

        qr_rgb = load_sample_image("qr_01.png", as_bgr=False)
        qr_detected, qr_text, _, qr_vis, _ = _detect_qr_region(qr_rgb)

        out_path = plot_and_show_panels(
            [
                {"title": f"Equalized contrast.jpg (std={eq_img.std():.1f})", "image": eq_img},
                {"title": "draw_histo() Equalized 32-bin", "image": eq_histo},
                {"title": f"sudoku.jpg Adaptive (Otsu T={otsu_t})", "image": th_adapt},
                {"title": "namecard_01.jpg Rectified Warp", "image": warped_card},
                {"title": f"Stereo Disparity (mean={disp.mean():.2f})", "image": disp_color},
                {"title": f"QR Detect (ok={qr_detected})", "image": qr_vis},
            ],
            out_name=cfg.out_filename,
            suptitle="ch02 Expert: Histogram, Threshold, Warp, Stereo & QR",
        )

    rel_out = str(out_path.relative_to(_REPO_ROOT))
    return {
        "mode": "expert",
        "backend": backend_name(),
        "manual_vs_cv_equalize_mae": round(eq_mae, 3),
        "otsu_threshold": otsu_t,
        "warped_shape": list(warped_card.shape),
        "disparity_mean": round(float(disp.mean()), 3),
        "qr_detected": qr_detected,
        "qr_decoded_text": qr_text,
        "saved_preview": rel_out,
        "visual_output": rel_out,
        "latency_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 Expert", run_expert())

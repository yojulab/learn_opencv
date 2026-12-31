"""step02: 그림자 조명 아래 전역 임계값(Global) vs Otsu vs 적응형(Mean/Gaussian) 이진화 비교.

[학습 목표]
- 고정 임계값(`T=127`) 이진화 및 `TRUNC` / `TOZERO` 변형의 동작 차이를 이해합니다.
- 클래스 간 분산($\\sigma_B^2$)을 최대화하는 Otsu 자동 임계값 산출 원리를 `cv2.THRESH_OTSU` 및 NumPy 구현으로 확인합니다.
- 그림자가 진 `sudoku.jpg`와 `book.jpg`에서 전역 이진화가 무너지는 이유와 지역 윈도우(`blockSize=11, C=4`) 기반 적응형 임계값(Mean/Gaussian)의 복원력을 비교합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/processing/GlobalThresholding.py`
- `etc/legacy_scripts/processing/Otsu’sBinarizationThresholding.py`
- `etc/legacy_scripts/processing/AdaptiveThresholding.py`
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from scipy import ndimage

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


def _otsu_threshold(gray: np.ndarray) -> tuple[int, np.ndarray]:
    """Otsu 클래스 간 분산 최대화 임계값을 구하고 이진 영상을 반환합니다."""
    cv2 = get_cv2()
    if cv2 is not None:
        t, th = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return int(round(t)), th

    # float64 캐스팅으로 대용량 히스토그램 누적합 제곱 시 int64 오버플로 방지
    hist, _ = np.histogram(gray.ravel(), bins=256, range=(0, 256))
    hist = hist.astype(np.float64)
    total = float(gray.size)
    w0 = np.cumsum(hist)
    m0 = np.cumsum(hist * np.arange(256, dtype=np.float64))
    m_tot = m0[-1]
    denom = w0 * (total - w0)
    between_var = np.where(denom > 0.0, ((m_tot * w0 - m0 * total) ** 2) / np.maximum(denom, 1.0), 0.0)
    t = int(np.argmax(between_var))
    th = np.where(gray > t, 255, 0).astype(np.uint8)
    return t, th


def _adaptive_threshold(gray: np.ndarray, mode: str = "mean", block_size: int = 11, c_val: int = 4) -> np.ndarray:
    """AdaptiveThresholding.py: 지역 평균(Mean) 또는 가우시안 가중 평균(Gaussian) 기반 이진화."""
    cv2 = get_cv2()
    if cv2 is not None:
        method = cv2.ADAPTIVE_THRESH_MEAN_C if mode == "mean" else cv2.ADAPTIVE_THRESH_GAUSSIAN_C
        return cv2.adaptiveThreshold(gray, 255, method, cv2.THRESH_BINARY, block_size, c_val)

    src = gray.astype(np.float32)
    if mode == "mean":
        local_ref = ndimage.uniform_filter(src, size=block_size, mode="nearest")
    else:
        sigma = 0.3 * ((block_size - 1) * 0.5 - 1) + 0.8
        local_ref = ndimage.gaussian_filter(src, sigma=sigma, mode="nearest")
    return np.where(src > (local_ref - float(c_val)), 255, 0).astype(np.uint8)


def run_step() -> dict:
    """sudoku.jpg 및 book.jpg에 대해 Global/Otsu/Adaptive Mean/Gaussian 4분할 이진화를 비교합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch02_step02_global_otsu_adaptive_threshold") as timer:
        sudoku_gray = _to_gray(load_sample_image("sudoku.jpg", as_bgr=False))
        book_gray = _to_gray(load_sample_image("book.jpg", as_bgr=False))

        # 1. 전역 임계값 (T=127)
        if cv2 is not None:
            _, th_global = cv2.threshold(sudoku_gray, 127, 255, cv2.THRESH_BINARY)
            _, th_trunc = cv2.threshold(sudoku_gray, 127, 255, cv2.THRESH_TRUNC)
        else:
            th_global = np.where(sudoku_gray > 127, 255, 0).astype(np.uint8)
            th_trunc = np.minimum(sudoku_gray, 127).astype(np.uint8)

        # 2. Otsu 자동 임계값
        otsu_t_sudoku, th_otsu = _otsu_threshold(sudoku_gray)
        otsu_t_book, th_book_otsu = _otsu_threshold(book_gray)

        # 3. 적응형 Mean & Gaussian (blockSize=11, C=4)
        th_adapt_mean = _adaptive_threshold(sudoku_gray, mode="mean", block_size=11, c_val=4)
        th_adapt_gauss = _adaptive_threshold(sudoku_gray, mode="gaussian", block_size=11, c_val=4)
        th_book_adapt = _adaptive_threshold(book_gray, mode="gaussian", block_size=11, c_val=4)

        # 4분할 격자 비교 이미지 (2x2)
        top_row = np.hstack([th_global, th_otsu])
        bot_row = np.hstack([th_adapt_mean, th_adapt_gauss])
        quad_grid = np.vstack([top_row, bot_row])

        gui_info = show_image(
            "ch02 step02: Sudoku 4-Way Thresholding",
            quad_grid,
            out_name="ch02_step02_sudoku_4split.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": "sudoku.jpg Original (Shadowed)", "image": sudoku_gray},
                {"title": "1. Global Threshold (T=127)", "image": th_global},
                {"title": f"2. Otsu Binarization (T={otsu_t_sudoku})", "image": th_otsu},
                {"title": "3. Adaptive Mean (11, C=4)", "image": th_adapt_mean},
                {"title": "4. Adaptive Gaussian (11, C=4)", "image": th_adapt_gauss},
                {"title": f"book.jpg Adaptive Gauss vs Otsu(T={otsu_t_book})", "image": th_book_adapt},
            ],
            out_name="ch02_step02_thresholding_comparison.png",
            suptitle="ch02 step02: Global vs Otsu vs Adaptive (Mean/Gaussian)",
        )

    return {
        "step": "step02",
        "feature": "global_otsu_adaptive_threshold",
        "backend": backend_name(),
        "otsu_threshold_sudoku": otsu_t_sudoku,
        "otsu_threshold_book": otsu_t_book,
        "trunc_max_intensity": int(th_trunc.max()),
        "white_pixel_ratios_sudoku": {
            "global_127": round(float((th_global > 0).mean()), 4),
            "otsu": round(float((th_otsu > 0).mean()), 4),
            "adaptive_mean": round(float((th_adapt_mean > 0).mean()), 4),
            "adaptive_gaussian": round(float((th_adapt_gauss > 0).mean()), 4),
        },
        "book_white_ratios": {
            "otsu": round(float((th_book_otsu > 0).mean()), 4),
            "adaptive_gaussian": round(float((th_book_adapt > 0).mean()), 4),
        },
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step02: Thresholding Comparison", run_step())

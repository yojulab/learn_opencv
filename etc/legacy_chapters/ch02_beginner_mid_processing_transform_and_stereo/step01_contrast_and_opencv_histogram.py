"""step01: 명암비(Contrast) 조절, draw_histo() 막대 히스토그램 직접 렌더링, 스트레칭·평활화 비교.

[학습 목표]
- `contrast.jpg`에 대해 선형 명암비 감소/증가 및 영상 평균(`avg`) 기준 명암 대비 조절 수식을 적용합니다.
- `licenseplate_01.jpg`의 32빈 히스토그램을 계산하고 `draw_histo()`로 OpenCV 스타일의 흑백 막대 히스토그램 영상을 직접 렌더링합니다.
- 히스토그램 스트레칭(`11.histogram_stretching.py`)과 누적 분포 함수(CDF) 기반 히스토그램 평활화(`12.histogram_equalize.py`)의 표준편차(대비) 향상 효과를 비교합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/processing/06.contrast.py`
- `etc/legacy_scripts/processing/09.draw_histogram.py`
- `etc/legacy_scripts/processing/11.histogram_stretching.py`
- `etc/legacy_scripts/processing/12.histogram_equalize.py`
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw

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


def draw_histo(hist: np.ndarray, shape: tuple[int, int] = (200, 256)) -> np.ndarray:
    """09.draw_histogram.py의 draw_histo()를 OpenCV/Pillow 양쪽 호환으로 구현합니다."""
    h_img, w_img = shape
    hist_flat = np.asarray(hist, dtype=np.float32).ravel()
    mx = float(hist_flat.max()) if hist_flat.size else 1.0
    norm = (hist_flat / max(mx, 1e-6)) * float(h_img)

    cv2 = get_cv2()
    hist_img = np.full((h_img, w_img), 255, dtype=np.uint8)
    gap = w_img / max(len(norm), 1)

    if cv2 is not None:
        for i, h_val in enumerate(norm):
            x = int(round(i * gap))
            w = max(1, int(round(gap)))
            cv2.rectangle(hist_img, (x, 0), (min(w_img - 1, x + w), int(round(h_val))), 0, cv2.FILLED)
        return cv2.flip(hist_img, 0)

    pil = Image.fromarray(hist_img)
    draw = ImageDraw.Draw(pil)
    for i, h_val in enumerate(norm):
        x = int(round(i * gap))
        w = max(1, int(round(gap)))
        draw.rectangle([x, 0, min(w_img - 1, x + w), int(round(h_val))], fill=0)
    return np.flipud(np.asarray(pil, dtype=np.uint8))


def _calc_hist(gray: np.ndarray, bins: int = 64) -> np.ndarray:
    cv2 = get_cv2()
    if cv2 is not None:
        return cv2.calcHist([gray], [0], None, [bins], [0, 256]).ravel()
    hist, _ = np.histogram(gray.ravel(), bins=bins, range=(0, 256))
    return hist.astype(np.float32)


def _histogram_stretching(gray: np.ndarray, bins: int = 64) -> tuple[np.ndarray, float, float]:
    """11.histogram_stretching.py: 최소/최대 유효 계급(low, high)을 0~255 전체로 선형 신장합니다."""
    hist = _calc_hist(gray, bins=bins)
    bin_width = 256.0 / bins
    nonzero = np.flatnonzero(hist > 0)
    low = float(nonzero[0] * bin_width) if nonzero.size else 0.0
    high = float(nonzero[-1] * bin_width) if nonzero.size else 255.0
    span = max(high - low, 1.0)

    idx = np.arange(256, dtype=np.float32)
    lut = np.clip((idx - low) * 255.0 / span, 0, 255).astype(np.uint8)
    cv2 = get_cv2()
    stretched = cv2.LUT(gray, lut) if cv2 is not None else lut[gray]
    return stretched, low, high


def _histogram_equalize(gray: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """12.histogram_equalize.py: 직접 CDF 누적합 평활화와 cv2.equalizeHist 결과를 비교합니다."""
    hist = _calc_hist(gray, bins=256).astype(np.float64)
    cdf = np.cumsum(hist)
    total = max(float(cdf[-1]), 1.0)
    lut_manual = np.clip(np.round((cdf / total) * 255.0), 0, 255).astype(np.uint8)
    manual_eq = lut_manual[gray]

    cv2 = get_cv2()
    if cv2 is not None:
        cv_eq = cv2.equalizeHist(gray)
    else:
        # OpenCV equalizeHist 표준 공식: non-zero 첫 CDF 기준 정규화
        nz = cdf[cdf > 0]
        cdf_min = float(nz[0]) if nz.size else 0.0
        denom = max(total - cdf_min, 1.0)
        lut_std = np.clip(np.round(((cdf - cdf_min) / denom) * 255.0), 0, 255).astype(np.uint8)
        cv_eq = lut_std[gray]

    mae = float(np.mean(np.abs(manual_eq.astype(np.float32) - cv_eq.astype(np.float32))))
    return manual_eq, cv_eq, mae


def run_step() -> dict:
    """명암비 조절, draw_histo() 렌더링, 스트레칭 및 평활화 비교 시각화를 수행합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch02_step01_contrast_and_opencv_histogram") as timer:
        # [1단계] contrast.jpg 명암비 조절 (06.contrast.py)
        contrast_gray = _to_gray(load_sample_image("contrast.jpg", as_bgr=False))
        avg_half = float(contrast_gray.mean()) / 2.0
        if cv2 is not None:
            noimage = np.zeros_like(contrast_gray)
            dst_low = np.clip(cv2.scaleAdd(contrast_gray, 0.2, noimage).astype(np.int16) + 20, 0, 255).astype(np.uint8)
            dst_high = cv2.addWeighted(contrast_gray, 2.0, noimage, 0, -avg_half)
        else:
            dst_low = np.clip(np.round(contrast_gray.astype(np.float32) * 0.2 + 20.0), 0, 255).astype(np.uint8)
            dst_high = np.clip(np.round(contrast_gray.astype(np.float32) * 2.0 - avg_half), 0, 255).astype(np.uint8)

        # [2단계] licenseplate_01.jpg 32빈 draw_histo() 막대 히스토그램 렌더링 (09.draw_histogram.py)
        plate_gray = _to_gray(load_sample_image("licenseplate_01.jpg", as_bgr=False))
        plate_hist32 = _calc_hist(plate_gray, bins=32)
        plate_hist_img = draw_histo(plate_hist32, shape=(200, 256))

        # [3단계] contrast.jpg 히스토그램 스트레칭 & 평활화 비교 (11 & 12)
        stretched, low_val, high_val = _histogram_stretching(contrast_gray, bins=64)
        manual_eq, cv_eq, eq_mae = _histogram_equalize(contrast_gray)
        eq_hist_img = draw_histo(_calc_hist(cv_eq, bins=32), shape=(200, 256))

        gui_info = show_image(
            "ch02 step01: draw_histo() & Contrast",
            plate_hist_img,
            out_name="ch02_step01_draw_histo_bar.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": f"contrast.jpg Orig (std={contrast_gray.std():.1f})", "image": contrast_gray},
                {"title": f"High Contrast (-avg/2, std={dst_high.std():.1f})", "image": dst_high},
                {"title": "licenseplate_01.jpg Gray", "image": plate_gray},
                {"title": "draw_histo() 32-Bin Bar Chart", "image": plate_hist_img},
                {"title": f"Stretched [{int(low_val)}..{int(high_val)}]", "image": stretched},
                {"title": f"Equalized (std={cv_eq.std():.1f}) & Histo", "image": eq_hist_img},
            ],
            out_name="ch02_step01_contrast_histogram.png",
            suptitle="ch02 step01: Contrast, draw_histo(), Stretching & Equalization",
        )

    return {
        "step": "step01",
        "feature": "contrast_and_opencv_histogram",
        "backend": backend_name(),
        "contrast_std_orig_low_high": [
            round(float(contrast_gray.std()), 2),
            round(float(dst_low.std()), 2),
            round(float(dst_high.std()), 2),
        ],
        "stretch_low_high": [low_val, high_val],
        "stretch_std": round(float(stretched.std()), 2),
        "equalize_std_before_after": [round(float(contrast_gray.std()), 2), round(float(cv_eq.std()), 2)],
        "manual_vs_cv_equalize_mae": round(eq_mae, 3),
        "draw_histo_shape": list(plate_hist_img.shape),
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step01: Contrast & Histogram", run_step())

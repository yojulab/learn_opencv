"""step02: 화소 행렬 직접 접근·수정 및 ROI 영역 반전(255 - ROI) 확대 시각화.

[학습 목표]
- 이미지 배열의 행렬 인덱싱 순서가 `(y, x)` 즉 `[row, col]`임을 이해하고 단일 화소 채널 값을 읽고 수정합니다.
- `book.jpg`에서 `(x, y) = (180, 37)`, `(w, h) = (15, 10)` ROI를 슬라이싱해 `15x10` 밝기 행렬 원소를 추출합니다.
- `invert_roi = 255 - roi` (`cv2.subtract(255, roi)`)로 음화 반전을 수행하고, 원본/반전 ROI를 확대해 시각적으로 비교합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/basic/03.pixel_value.py`
- `etc/legacy_scripts/processing/AccessingModifying_Pixels.py`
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


def _draw_roi_box_on_gray(gray: np.ndarray, x: int, y: int, w: int, h: int) -> np.ndarray:
    """그레이스케일 이미지 복사본 위에 ROI 경계 사각형을 표시한 RGB 이미지를 반환합니다."""
    rgb = np.stack([gray, gray, gray], axis=-1)
    cv2 = get_cv2()
    if cv2 is not None:
        cv2.rectangle(rgb, (x, y), (x + w, y + h), (255, 80, 80), 2)
        return rgb
    pil = Image.fromarray(rgb)
    draw = ImageDraw.Draw(pil)
    draw.rectangle([x, y, x + w, y + h], outline=(255, 80, 80), width=2)
    return np.asarray(pil, dtype=np.uint8)


def _zoom_nearest_gray(patch: np.ndarray, scale: int = 16) -> np.ndarray:
    """작은 ROI 패치를 픽셀 경계가 또렷하게 보이도록 최근접 보간(NEAREST)으로 확대합니다."""
    h, w = patch.shape[:2]
    cv2 = get_cv2()
    if cv2 is not None:
        return cv2.resize(patch, (w * scale, h * scale), interpolation=cv2.INTER_NEAREST)
    return np.asarray(
        Image.fromarray(patch).resize((w * scale, h * scale), Image.Resampling.NEAREST),
        dtype=np.uint8,
    )


def run_step() -> dict:
    """book.jpg의 (180,37,15,10) ROI 행렬 추출·반전 및 load_image.jpg 단일 화소 수정 실습을 실행합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_step02_pixel_matrix_access_and_invert") as timer:
        # [1단계] AccessingModifying_Pixels.py: 컬러 화소 읽기/수정 및 이미지 속성 확인
        color_img = load_sample_image("load_image.jpg", as_bgr=False).copy()
        orig_px_100 = [int(v) for v in color_img[100, 100]]
        orig_red_10 = int(color_img[10, 10, 0])
        color_img[100, 100] = [255, 255, 255]
        color_img[10, 10, 0] = 100
        modified_px_100 = [int(v) for v in color_img[100, 100]]
        modified_red_10 = int(color_img[10, 10, 0])

        # [2단계] 03.pixel_value.py: book.jpg 그레이스케일 로드 및 (x,y)=(180,37), (w,h)=(15,10) ROI 추출
        book_rgb = load_sample_image("book.jpg", as_bgr=False)
        if cv2 is not None:
            book_gray = cv2.cvtColor(book_rgb, cv2.COLOR_RGB2GRAY)
        else:
            book_gray = np.clip(
                np.round(0.299 * book_rgb[..., 0] + 0.587 * book_rgb[..., 1] + 0.114 * book_rgb[..., 2]),
                0,
                255,
            ).astype(np.uint8)

        x, y, w, h = 180, 37, 15, 10
        # NumPy/Mat 슬라이싱은 (y, x) 즉 [row_start:row_end, col_start:col_end] 순서!
        roi_img = book_gray[y : y + h, x : x + w].copy()

        # [3단계] 화소 반전: 255 - roi (포화 연산 subtract 사용)
        if cv2 is not None:
            invert_img = cv2.subtract(255, roi_img)
        else:
            invert_img = (255 - roi_img.astype(np.int16)).clip(0, 255).astype(np.uint8)

        # 원본 + 반전 합이 모든 원소에서 255인지 수학적 불변식 검증
        invert_sum_255 = bool(np.all((roi_img.astype(np.int16) + invert_img.astype(np.int16)) == 255))

        # [4단계] 반전된 ROI를 적용한 이미지와 확대 패널 시각화
        book_inverted_overlay = book_gray.copy()
        book_inverted_overlay[y : y + h, x : x + w] = invert_img
        marked_book = _draw_roi_box_on_gray(book_inverted_overlay, x, y, w, h)
        roi_zoom = _zoom_nearest_gray(roi_img, scale=16)
        inv_zoom = _zoom_nearest_gray(invert_img, scale=16)

        gui_info = show_image(
            "ch01 step02: book.jpg ROI Invert",
            marked_book,
            out_name="ch01_step02_book_roi_box.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": f"book.jpg ROI Box (x={x}, y={y}, {w}x{h})", "image": marked_book},
                {"title": "Original ROI (15x10 Zoom x16)", "image": roi_zoom},
                {"title": "Inverted ROI: 255 - ROI (Zoom x16)", "image": inv_zoom},
                {"title": "ROI Row-0 Intensity Profile", "y": [float(v) for v in roi_img[0]], "kind": "bar"},
            ],
            out_name="ch01_step02_pixel_matrix_invert.png",
            suptitle="ch01 step02: Pixel Access & 255 - ROI Inversion",
        )

    return {
        "step": "step02",
        "feature": "pixel_matrix_access_and_invert",
        "backend": backend_name(),
        "pixel_access_demo": {
            "orig_rgb_100_100": orig_px_100,
            "modified_rgb_100_100": modified_px_100,
            "orig_red_10_10": orig_red_10,
            "modified_red_10_10": modified_red_10,
        },
        "roi_coords": {"x": x, "y": y, "w": w, "h": h},
        "roi_shape": [int(v) for v in roi_img.shape],
        "roi_sample_row0": [int(v) for v in roi_img[0]],
        "roi_stats": {
            "min": int(roi_img.min()),
            "max": int(roi_img.max()),
            "mean": round(float(roi_img.mean()), 2),
        },
        "inverted_stats": {
            "min": int(invert_img.min()),
            "max": int(invert_img.max()),
            "mean": round(float(invert_img.mean()), 2),
        },
        "invert_sum_255_verified": invert_sum_255,
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step02: Pixel Matrix & Invert", run_step())

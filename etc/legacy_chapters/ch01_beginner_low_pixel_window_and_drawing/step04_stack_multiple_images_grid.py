"""step04: 6단계 기초 영상처리 파이프라인(흑백·블러·Canny·팽창·침식)과 2x3 다중 이미지 격자 병합(stackImages).

[학습 목표]
- `lena.png`에 대해 원본 → 그레이스케일 → 가우시안 블러(7x7) → Canny 에지 → 팽창(Dilate) → 침식(Erode) 6단계를 순차 적용합니다.
- 서로 다른 채널 수(2D 그레이스케일 vs 3D RGB)와 크기의 이미지를 `stack_images()` 유틸리티로 자동 정규화해 2x3 격자로 병합합니다.
- 팽창/침식 모폴로지 연산이 에지 연결성 및 픽셀 비율에 미치는 변화를 수치로 확인합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/basic/JoinMultipleImages.py`
- `etc/legacy_scripts/basic/Gray_Scale_Blur_EdgeDetection_Dialation_Erosion.py`
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image
from scipy import ndimage

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels, show_image
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def _to_rgb(img: np.ndarray) -> np.ndarray:
    """2D 그레이스케일 이미지를 3채널 RGB로 확장해 np.hstack/vstack 시 차원 불일치 오류를 방지합니다."""
    if img.ndim == 2:
        return np.stack([img, img, img], axis=-1)
    return img[..., :3]


def stack_images(scale: float, img_array: list[list[np.ndarray]] | list[np.ndarray]) -> np.ndarray:
    """JoinMultipleImages.py의 stackImages 함수를 OpenCV/Pillow 양쪽 백엔드 호환으로 구현합니다."""
    cv2 = get_cv2()
    rows_available = isinstance(img_array[0], list)

    def _resize(im: np.ndarray, target_wh: tuple[int, int]) -> np.ndarray:
        w, h = target_wh
        if cv2 is not None:
            return cv2.resize(im, (w, h))
        return np.asarray(Image.fromarray(im).resize((w, h), Image.Resampling.BILINEAR), dtype=np.uint8)

    if rows_available:
        grid = img_array  # type: ignore[assignment]
        base_h, base_w = grid[0][0].shape[:2]
        target_wh = (max(16, int(round(base_w * scale))), max(16, int(round(base_h * scale))))
        row_strips: list[np.ndarray] = []
        for row in grid:
            tiles = [_to_rgb(_resize(tile, target_wh)) for tile in row]
            row_strips.append(np.hstack(tiles))
        return np.vstack(row_strips)

    flat = img_array  # type: ignore[assignment]
    base_h, base_w = flat[0].shape[:2]
    target_wh = (max(16, int(round(base_w * scale))), max(16, int(round(base_h * scale))))
    tiles = [_to_rgb(_resize(tile, target_wh)) for tile in flat]
    return np.hstack(tiles)


def _preprocess_6stages(rgb: np.ndarray) -> dict[str, np.ndarray]:
    """원본·흑백·가우시안블러·Canny·팽창·침식 6단계 영상처리 파이프라인을 수행합니다."""
    cv2 = get_cv2()
    if cv2 is not None:
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        blur = cv2.GaussianBlur(gray, (7, 7), 0)
        canny = cv2.Canny(rgb, 150, 200)
        kernel = np.ones((5, 5), np.uint8)
        dilated = cv2.dilate(canny, kernel, iterations=1)
        eroded = cv2.erode(dilated, kernel, iterations=1)
    else:
        # NumPy + SciPy 경량 폴백 파이프라인
        gray = np.clip(
            np.round(0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]),
            0,
            255,
        ).astype(np.uint8)
        blur_f = ndimage.gaussian_filter(gray.astype(np.float32), sigma=1.4)
        blur = np.clip(np.round(blur_f), 0, 255).astype(np.uint8)
        gx = ndimage.sobel(blur_f, axis=1)
        gy = ndimage.sobel(blur_f, axis=0)
        mag = np.hypot(gx, gy)
        # 상위 12% 에지 기울기 추출로 Canny 에지 맵 근사
        thresh = float(np.percentile(mag, 88.0))
        canny = np.where(mag >= thresh, 255, 0).astype(np.uint8)
        struct = np.ones((5, 5), dtype=bool)
        dilated = (ndimage.binary_dilation(canny > 0, structure=struct).astype(np.uint8)) * 255
        eroded = (ndimage.binary_erosion(dilated > 0, structure=struct).astype(np.uint8)) * 255

    return {
        "original": rgb,
        "gray": gray,
        "blur": blur,
        "canny": canny,
        "dilated": dilated,
        "eroded": eroded,
    }


def run_step() -> dict:
    """lena.png 6단계 파이프라인을 2x3 stack_images 격자로 합쳐 시각화합니다."""
    seed_everything(42)
    with measure_latency("ch01_step04_stack_multiple_images_grid") as timer:
        lena = load_sample_image("lena.png", as_bgr=False)
        stages = _preprocess_6stages(lena)

        stacked_grid = stack_images(
            0.5,
            [
                [stages["original"], stages["gray"], stages["blur"]],
                [stages["canny"], stages["dilated"], stages["eroded"]],
            ],
        )

        gui_info = show_image(
            "ch01 step04: 2x3 Stack Grid",
            stacked_grid,
            out_name="ch01_step04_stacked_grid.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": "1. Original (RGB)", "image": stages["original"]},
                {"title": "2. Grayscale", "image": stages["gray"]},
                {"title": "3. Gaussian Blur (7x7)", "image": stages["blur"]},
                {"title": "4. Canny Edge", "image": stages["canny"]},
                {"title": "5. Dilation (5x5)", "image": stages["dilated"]},
                {"title": "6. Erosion (5x5)", "image": stages["eroded"]},
            ],
            out_name="ch01_step04_6stage_panels.png",
            suptitle="ch01 step04: 6-Stage Processing & stackImages(2x3)",
        )

    return {
        "step": "step04",
        "feature": "stack_multiple_images_grid",
        "backend": backend_name(),
        "stacked_shape": list(stacked_grid.shape),
        "stacked_grid_path": gui_info["saved_path"],
        "edge_pixel_ratio": round(float((stages["canny"] > 0).mean()), 4),
        "dilated_pixel_ratio": round(float((stages["dilated"] > 0).mean()), 4),
        "eroded_pixel_ratio": round(float((stages["eroded"] > 0).mean()), 4),
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step04: Stack Multiple Images Grid", run_step())

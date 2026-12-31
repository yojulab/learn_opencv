"""ch01 Expert: Pydantic 설정 기반 I/O·ROI 반전·브러시 캔버스·6단계 stackImages 통합 파이프라인."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image
from pydantic import BaseModel, Field

from chapters.ch01_beginner_low_pixel_window_and_drawing.step03_drawing_shapes_and_brush_canvas import (
    _draw_virtual_brush_canvas,
)
from chapters.ch01_beginner_low_pixel_window_and_drawing.step04_stack_multiple_images_grid import (
    _preprocess_6stages,
    stack_images,
)
from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


class PixelWindowDrawingConfig(BaseModel):
    seed: int = 42
    roi_x: int = Field(default=180, ge=0)
    roi_y: int = Field(default=37, ge=0)
    roi_w: int = Field(default=15, ge=4, le=128)
    roi_h: int = Field(default=10, ge=4, le=128)
    stack_scale: float = Field(default=0.5, gt=0.1, le=1.0)
    out_filename: str = "ch01_expert_overview.png"


def run_expert(config: PixelWindowDrawingConfig | None = None) -> dict:
    """Pydantic 설정 검증과 함께 ch01 전체 파이프라인을 실행하고 비교 패널 PNG를 저장합니다."""
    cfg = config or PixelWindowDrawingConfig()
    seed_everything(cfg.seed)
    cv2 = get_cv2()

    with measure_latency("ch01_expert") as timer:
        # 1. book.jpg ROI 반전 검증
        book_rgb = load_sample_image("book.jpg", as_bgr=False)
        if cv2 is not None:
            book_gray = cv2.cvtColor(book_rgb, cv2.COLOR_RGB2GRAY)
        else:
            book_gray = np.clip(
                np.round(0.299 * book_rgb[..., 0] + 0.587 * book_rgb[..., 1] + 0.114 * book_rgb[..., 2]),
                0,
                255,
            ).astype(np.uint8)

        roi = book_gray[cfg.roi_y : cfg.roi_y + cfg.roi_h, cfg.roi_x : cfg.roi_x + cfg.roi_w]
        inv_roi = (255 - roi).astype(np.uint8)
        roi_invert_verified = bool(np.all((roi.astype(np.int16) + inv_roi.astype(np.int16)) == 255))
        inv_zoom = np.asarray(
            Image.fromarray(inv_roi).resize((cfg.roi_w * 14, cfg.roi_h * 14), Image.Resampling.NEAREST),
            dtype=np.uint8,
        )

        # 2. 가상 브러시 캔버스 생성
        brush_canvas, stroke_points = _draw_virtual_brush_canvas()

        # 3. lena.png 6단계 파이프라인 & 2x3 stack_images 격자 합성
        lena_rgb = load_sample_image("lena.png", as_bgr=False)
        stages = _preprocess_6stages(lena_rgb)
        stacked_grid = stack_images(
            cfg.stack_scale,
            [
                [stages["original"], stages["gray"], stages["blur"]],
                [stages["canny"], stages["dilated"], stages["eroded"]],
            ],
        )

        out_path = plot_and_show_panels(
            [
                {"title": "book.jpg ROI (255 - ROI) Zoom", "image": inv_zoom},
                {"title": f"Virtual Brush ({stroke_points} strokes)", "image": brush_canvas},
                {"title": "6-Stage Canny Edge", "image": stages["canny"]},
                {"title": "6-Stage Dilated (5x5)", "image": stages["dilated"]},
                {"title": "6-Stage Eroded (5x5)", "image": stages["eroded"]},
                {"title": f"stackImages 2x3 {list(stacked_grid.shape[:2])}", "image": stacked_grid},
            ],
            out_name=cfg.out_filename,
            suptitle="ch01 Expert: Pixel/ROI, Brush Canvas & 6-Stage Stack",
        )

    rel_out = str(out_path.relative_to(_REPO_ROOT))
    return {
        "mode": "expert",
        "backend": backend_name(),
        "roi_invert_verified": roi_invert_verified,
        "brush_stroke_points": stroke_points,
        "pipeline_edge_ratio": round(float((stages["canny"] > 0).mean()), 4),
        "stacked_grid_shape": list(stacked_grid.shape),
        "saved_preview": rel_out,
        "visual_output": rel_out,
        "latency_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 Expert", run_expert())

"""step03: 기본 도형 드로잉(선·사각형·원·타원·다각형·텍스트)과 트랙바 팔레트·가상 브러시 캔버스.

[학습 목표]
- 빈 검은 캔버스(`np.zeros((512, 512, 3), np.uint8)`) 위에 직선, 사각형, 채운 원, 반타원, 다각형, 텍스트를 그립니다.
- 트랙바(R, G, B 슬라이더)로 캔버스 색상을 조절하는 `TrackbarColorPalette.py` 개념을 컬러 팔레트 배너로 시각화합니다.
- 마우스 드래그 콜백(`MouseasPaint-Brush.py`)의 원/사각형 브러시 궤적을 결정론적 가상 드래그 경로로 재현합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/basic/DrawingFunctions.py`
- `etc/legacy_scripts/basic/MouseasPaint-Brush.py`
- `etc/legacy_scripts/basic/MouseasPaint-Brush_circle.py`
- `etc/legacy_scripts/basic/MouseasPaint-Brush_rectangle.py`
- `etc/legacy_scripts/basic/TrackbarColorPalette.py`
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


def _draw_geometry_canvas() -> np.ndarray:
    """DrawingFunctions.py의 6종 기본 도형(선·사각형·원·타원·다각형·텍스트)을 RGB 캔버스에 그립니다."""
    cv2 = get_cv2()
    canvas = np.zeros((512, 512, 3), dtype=np.uint8)

    if cv2 is not None:
        # 주의: cv2는 BGR이지만 본 캔버스는 RGB 표기를 위해 (R, G, B) 색상 튜플 직접 전달
        cv2.line(canvas, (0, 0), (511, 511), (60, 140, 255), 5)
        cv2.rectangle(canvas, (384, 0), (510, 128), (40, 220, 90), 3)
        cv2.circle(canvas, (447, 63), 63, (235, 65, 65), -1)
        cv2.ellipse(canvas, (256, 256), (100, 50), 0, 0, 180, (70, 140, 255), -1)
        pts = np.array([[10, 5], [20, 30], [70, 20], [50, 10]], np.int32).reshape((-1, 1, 2))
        cv2.polylines(canvas, [pts], True, (255, 220, 40), 2)
        cv2.putText(canvas, "OpenCV", (10, 480), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (255, 255, 255), 3, cv2.LINE_AA)
        return canvas

    pil = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil)
    draw.line([(0, 0), (511, 511)], fill=(60, 140, 255), width=5)
    draw.rectangle([384, 0, 510, 128], outline=(40, 220, 90), width=3)
    draw.ellipse([447 - 63, 63 - 63, 447 + 63, 63 + 63], fill=(235, 65, 65))
    draw.pieslice([256 - 100, 256 - 50, 256 + 100, 256 + 50], start=0, end=180, fill=(70, 140, 255))
    draw.polygon([(10, 5), (20, 30), (70, 20), (50, 10)], outline=(255, 220, 40), width=2)
    draw.text((24, 430), "OpenCV", fill=(255, 255, 255))
    return np.asarray(pil, dtype=np.uint8)


def _draw_trackbar_palette_banner() -> tuple[np.ndarray, list[list[int]]]:
    """TrackbarColorPalette.py의 R/G/B 트랙바 제어 개념을 시각화한 컬러 팔레트 배너를 생성합니다."""
    swatches = [
        [235, 70, 70],
        [240, 165, 45],
        [55, 200, 105],
        [55, 160, 240],
        [155, 95, 235],
    ]
    h, w = 220, 512
    banner = np.full((h, w, 3), 24, dtype=np.uint8)
    seg_w = w // len(swatches)
    for idx, rgb in enumerate(swatches):
        x0 = idx * seg_w
        x1 = w if idx == len(swatches) - 1 else (idx + 1) * seg_w
        banner[20:115, x0 + 6 : x1 - 6] = rgb

    # 하단에는 활성 RGB 트랙바 [200, 120, 230] 슬라이더 위치 바 표시
    active_rgb = [200, 120, 230]
    cv2 = get_cv2()
    if cv2 is not None:
        for ch_idx, (label, val, col) in enumerate(
            [("R", active_rgb[0], (235, 70, 70)), ("G", active_rgb[1], (60, 210, 100)), ("B", active_rgb[2], (70, 145, 245))]
        ):
            y_bar = 140 + ch_idx * 24
            cv2.line(banner, (55, y_bar), (465, y_bar), (95, 100, 115), 3)
            knob_x = int(55 + (val / 255.0) * 410)
            cv2.circle(banner, (knob_x, y_bar), 7, col, -1)
            cv2.putText(banner, f"{label}:{val}", (8, y_bar + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (230, 235, 245), 1)
    else:
        pil = Image.fromarray(banner)
        draw = ImageDraw.Draw(pil)
        for ch_idx, (label, val, col) in enumerate(
            [("R", active_rgb[0], (235, 70, 70)), ("G", active_rgb[1], (60, 210, 100)), ("B", active_rgb[2], (70, 145, 245))]
        ):
            y_bar = 140 + ch_idx * 24
            draw.line([(55, y_bar), (465, y_bar)], fill=(95, 100, 115), width=3)
            knob_x = int(55 + (val / 255.0) * 410)
            draw.ellipse([knob_x - 6, y_bar - 6, knob_x + 6, y_bar + 6], fill=col)
            draw.text((8, y_bar - 6), f"{label}:{val}", fill=(230, 235, 245))
        banner = np.asarray(pil, dtype=np.uint8)

    return banner, swatches


def _draw_virtual_brush_canvas() -> tuple[np.ndarray, int]:
    """MouseasPaint-Brush.py의 원/사각형 브러시 드래그 콜백 궤적을 비대화형으로 시뮬레이션합니다."""
    canvas = np.full((512, 512, 3), 18, dtype=np.uint8)
    ts = np.linspace(0.0, 2.0 * np.pi, 48)
    circle_pts = [(int(256 + 170 * np.cos(t)), int(220 + 110 * np.sin(2 * t))) for t in ts]
    rect_boxes = [(40 + i * 38, 385, 72 + i * 38, 455) for i in range(11)]

    cv2 = get_cv2()
    if cv2 is not None:
        # 'm' 키 전환 후 원 브러시 모드(mode=False) 궤적
        for idx, (cx, cy) in enumerate(circle_pts):
            col = (240, 80 + (idx * 3) % 150, 90)
            cv2.circle(canvas, (cx, cy), 10, col, -1)
        # 사각형 드래그 모드(mode=True) 궤적
        for idx, (x1, y1, x2, y2) in enumerate(rect_boxes):
            fill_mode = -1 if idx % 2 == 0 else 2
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (55, 215, 110), fill_mode)
        cv2.putText(canvas, "Virtual Brush (Circle + Rect)", (18, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (240, 240, 245), 2)
    else:
        pil = Image.fromarray(canvas)
        draw = ImageDraw.Draw(pil)
        for idx, (cx, cy) in enumerate(circle_pts):
            col = (240, 80 + (idx * 3) % 150, 90)
            draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=col)
        for idx, (x1, y1, x2, y2) in enumerate(rect_boxes):
            if idx % 2 == 0:
                draw.rectangle([x1, y1, x2, y2], fill=(55, 215, 110))
            else:
                draw.rectangle([x1, y1, x2, y2], outline=(55, 215, 110), width=2)
        draw.text((18, 18), "Virtual Brush (Circle + Rect)", fill=(240, 240, 245))
        canvas = np.asarray(pil, dtype=np.uint8)

    return canvas, len(circle_pts) + len(rect_boxes)


def run_step() -> dict:
    """도형 드로잉, 트랙바 팔레트 배너, 가상 마우스 브러시 캔버스를 생성·시각화합니다."""
    seed_everything(42)
    with measure_latency("ch01_step03_drawing_shapes_and_brush_canvas") as timer:
        geom_canvas = _draw_geometry_canvas()
        palette_banner, palette_colors = _draw_trackbar_palette_banner()
        brush_canvas, stroke_points = _draw_virtual_brush_canvas()

        geom_nonzero = int(np.any(geom_canvas > 0, axis=-1).sum())
        brush_painted = int(np.any(brush_canvas > 25, axis=-1).sum())

        gui_info = show_image(
            "ch01 step03: Virtual Brush Canvas",
            brush_canvas,
            out_name="ch01_step03_brush_canvas.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": "DrawingFunctions (6 Primitives)", "image": geom_canvas},
                {"title": "Virtual Mouse Brush (Circle & Rect)", "image": brush_canvas},
                {"title": "Trackbar Color Palette Banner", "image": palette_banner},
            ],
            out_name="ch01_step03_drawing_and_brush.png",
            suptitle="ch01 step03: Drawing Primitives, Palette & Virtual Brush",
        )

    return {
        "step": "step03",
        "feature": "drawing_shapes_and_brush_canvas",
        "backend": backend_name(),
        "canvas_shape": list(geom_canvas.shape),
        "drawn_primitives_pixels": geom_nonzero,
        "brush_stroke_points": stroke_points,
        "brush_painted_pixels": brush_painted,
        "palette_colors_rgb": palette_colors,
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step03: Drawing & Brush Canvas", run_step())

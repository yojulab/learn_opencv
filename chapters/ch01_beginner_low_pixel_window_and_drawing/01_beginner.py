"""ch01 Beginner: 이미지 로드/창 표시, (180,37,15,10) ROI 반전, 기본 도형 그리기 입문 실습."""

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


def run_beginner() -> dict:
    """입문자 초 단계 핵심: 이미지 읽기/표시, 화소 ROI 반전, 캔버스 도형 그리기를 실행합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_beginner") as timer:
        # 1. load_image.jpg와 book.jpg 로드
        load_rgb = load_sample_image("load_image.jpg", as_bgr=False)
        book_rgb = load_sample_image("book.jpg", as_bgr=False)
        if cv2 is not None:
            book_gray = cv2.cvtColor(book_rgb, cv2.COLOR_RGB2GRAY)
        else:
            book_gray = np.clip(
                np.round(0.299 * book_rgb[..., 0] + 0.587 * book_rgb[..., 1] + 0.114 * book_rgb[..., 2]),
                0,
                255,
            ).astype(np.uint8)

        # 2. (x, y) = (180, 37), (w, h) = (15, 10) ROI 추출 및 255 - roi 반전
        x, y, w, h = 180, 37, 15, 10
        roi = book_gray[y : y + h, x : x + w].copy()
        roi_inv = (255 - roi).astype(np.uint8)

        # 3. 기본 도형 캔버스(선·사각형·원·텍스트) 생성
        canvas = np.zeros((256, 256, 3), dtype=np.uint8)
        if cv2 is not None:
            cv2.line(canvas, (16, 16), (240, 240), (60, 150, 255), 3)
            cv2.rectangle(canvas, (30, 30), (140, 120), (50, 220, 110), 2)
            cv2.circle(canvas, (190, 80), 34, (240, 80, 80), -1)
            cv2.putText(canvas, "Beginner", (24, 232), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
        else:
            pil = Image.fromarray(canvas)
            draw = ImageDraw.Draw(pil)
            draw.line([(16, 16), (240, 240)], fill=(60, 150, 255), width=3)
            draw.rectangle([30, 30, 140, 120], outline=(50, 220, 110), width=2)
            draw.ellipse([190 - 34, 80 - 34, 190 + 34, 80 + 34], fill=(240, 80, 80))
            draw.text((24, 210), "Beginner", fill=(255, 255, 255))
            canvas = np.asarray(pil, dtype=np.uint8)

        # 4. show_image + plot_and_show_panels 시각화
        gui_info = show_image(
            "ch01 Beginner: load_image.jpg",
            load_rgb,
            out_name="ch01_beginner_window.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": f"load_image.jpg {list(load_rgb.shape)}", "image": load_rgb},
                {"title": "book.jpg Inverted ROI (15x10)", "image": roi_inv},
                {"title": "Basic Shapes Canvas", "image": canvas},
            ],
            out_name="ch01_beginner_summary.png",
            suptitle="ch01 Beginner: Pixel I/O, ROI Invert & Shapes",
        )

    return {
        "mode": "beginner",
        "backend": backend_name(),
        "load_image_shape": list(load_rgb.shape),
        "book_roi_shape": list(roi.shape),
        "book_roi_mean": round(float(roi.mean()), 2),
        "inverted_roi_mean": round(float(roi_inv.mean()), 2),
        "canvas_nonzero_pixels": int(np.any(canvas > 0, axis=-1).sum()),
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 Beginner", run_beginner())

"""step01: 이미지 입출력(컬러/흑백), MIME·메타데이터 확인, 압축 저장 검증 및 창 표시 실습.

[학습 목표]
- `load_image.jpg`와 `lena.png`를 컬러(RGB/BGR) 및 흑백(Grayscale) 모드로 읽고 `shape`/`dtype`/`size`를 확인합니다.
- `mimetypes.guess_type()`으로 이미지·비디오·XML 자산의 MIME 타입을 판별하는 실무 유틸리티를 익힙니다.
- PNG 무손실 압축(`IMWRITE_PNG_COMPRESSION=0`)과 JPEG 손실 압축(`IMWRITE_JPEG_QUALITY=90`)의 저장 후 재로드 차이를 정량(MAE)으로 검증합니다.
- `cv2.namedWindow` / `cv2.moveWindow` 창 배치 개념과 `show_image()` / `plot_and_show_panels()` 시각화를 실행합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/basic/read_write_image.py`
- `etc/legacy_scripts/basic/file_information.py`
- `etc/legacy_scripts/basic/01.move_window.py`
"""

from __future__ import annotations

import mimetypes
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image

from shared.cv_backend import (
    OUTPUT_DIR,
    backend_name,
    can_use_gui_display,
    get_cv2,
    plot_and_show_panels,
    show_image,
)
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def _to_grayscale(rgb: np.ndarray) -> np.ndarray:
    """RGB 이미지를 단일 채널 uint8 흑백(Grayscale) 이미지로 변환합니다."""
    cv2 = get_cv2()
    if cv2 is not None:
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    # ITU-R BT.601 표준 휘도 공식: Y = 0.299 R + 0.587 G + 0.114 B
    gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    return np.clip(np.round(gray), 0, 255).astype(np.uint8)


def _create_window_move_preview() -> np.ndarray:
    """01.move_window.py의 (150, 150) 및 (400, 50) 창 배치 개념을 한 장의 미리보기로 생성합니다."""
    cv2 = get_cv2()
    # 01.move_window.py: 200x400 밝기 200 회색 바탕 창 2개 생성 개념
    win_box = np.full((200, 400, 3), 200, dtype=np.uint8)
    desktop = np.full((320, 620, 3), 36, dtype=np.uint8)

    # 가상 데스크톱 캔버스(축소 좌표계)에 Position1(150,150), Position2(400,50) 배치
    p1_x, p1_y, p1_w, p1_h = 60, 110, 220, 120
    p2_x, p2_y, p2_w, p2_h = 260, 35, 220, 120
    desktop[p1_y : p1_y + p1_h, p1_x : p1_x + p1_w] = win_box[:p1_h, :p1_w]
    desktop[p2_y : p2_y + p2_h, p2_x : p2_x + p2_w] = 225

    if cv2 is not None:
        cv2.rectangle(desktop, (p1_x, p1_y), (p1_x + p1_w, p1_y + p1_h), (80, 180, 255), 2)
        cv2.putText(desktop, "Position1 (150,150)", (p1_x + 8, p1_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (20, 40, 80), 1)
        cv2.rectangle(desktop, (p2_x, p2_y), (p2_x + p2_w, p2_y + p2_h), (80, 220, 140), 2)
        cv2.putText(desktop, "Position2 (400,50)", (p2_x + 8, p2_y + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (20, 60, 40), 1)

        # 실제 X11 디스플레이 연결 시 moveWindow 데모 창을 잠시 띄움
        if can_use_gui_display():
            try:
                cv2.namedWindow("Position1", cv2.WINDOW_AUTOSIZE)
                cv2.namedWindow("Position2")
                cv2.moveWindow("Position1", 150, 150)
                cv2.moveWindow("Position2", 400, 50)
                cv2.imshow("Position1", win_box)
                cv2.imshow("Position2", win_box)
                cv2.waitKey(300)
                cv2.destroyAllWindows()
            except Exception:
                pass
    return desktop


def run_step() -> dict:
    """load_image.jpg와 lena.png의 컬러/흑백 로드, 메타데이터·MIME 확인, PNG/JPG 저장 및 시각화를 수행합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_step01_read_write_and_imshow_window") as timer:
        # [1단계] 파일 MIME 타입 판별 (file_information.py)
        mime_samples = {
            "load_image.jpg": mimetypes.guess_type("data/images/load_image.jpg")[0],
            "lena.png": mimetypes.guess_type("data/images/lena.png")[0],
            "roadway_01.mp4": mimetypes.guess_type("data/videos/roadway_01.mp4")[0],
            "haarcascade_frontalface_default.xml": mimetypes.guess_type(
                "data/haar_cascades/haarcascade_frontalface_default.xml"
            )[0],
        }

        # [2단계] 컬러(RGB) 및 흑백(Grayscale) 이미지 로드 + 메타데이터 점검
        load_rgb = load_sample_image("load_image.jpg", as_bgr=False)
        lena_rgb = load_sample_image("lena.png", as_bgr=False)
        load_gray = _to_grayscale(load_rgb)
        lena_gray = _to_grayscale(lena_rgb)

        # [3단계] PNG 무손실 저장 vs JPEG 손실 저장 후 재로드 오차 검증 (read_write_image.py)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        png_path = OUTPUT_DIR / "ch01_step01_saved_lossless.png"
        jpg_path = OUTPUT_DIR / "ch01_step01_saved_q90.jpg"

        if cv2 is not None:
            load_bgr = cv2.cvtColor(load_rgb, cv2.COLOR_RGB2BGR)
            cv2.imwrite(str(png_path), load_bgr, [cv2.IMWRITE_PNG_COMPRESSION, 0])
            cv2.imwrite(str(jpg_path), load_bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
            reloaded_png = cv2.cvtColor(cv2.imread(str(png_path)), cv2.COLOR_BGR2RGB)
            reloaded_jpg = cv2.cvtColor(cv2.imread(str(jpg_path)), cv2.COLOR_BGR2RGB)
        else:
            Image.fromarray(load_rgb).save(png_path, format="PNG", compress_level=0)
            Image.fromarray(load_rgb).save(jpg_path, format="JPEG", quality=90)
            reloaded_png = np.asarray(Image.open(png_path).convert("RGB"), dtype=np.uint8)
            reloaded_jpg = np.asarray(Image.open(jpg_path).convert("RGB"), dtype=np.uint8)

        png_lossless = bool(np.array_equal(load_rgb, reloaded_png))
        jpg_mae = float(np.mean(np.abs(load_rgb.astype(np.float32) - reloaded_jpg.astype(np.float32))))

        # [4단계] 창 배치 프리뷰 생성 및 show_image() / plot_and_show_panels() 활성 시각화
        win_preview = _create_window_move_preview()
        gui_info = show_image(
            "ch01 step01: load_image.jpg",
            load_rgb,
            out_name="ch01_step01_single_window.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": f"load_image.jpg Color {list(load_rgb.shape)}", "image": load_rgb},
                {"title": f"load_image.jpg Gray {list(load_gray.shape)}", "image": load_gray},
                {"title": f"lena.png Color {list(lena_rgb.shape)}", "image": lena_rgb},
                {"title": "01.move_window Layout (150,150)/(400,50)", "image": win_preview},
            ],
            out_name="ch01_step01_io_and_window_panels.png",
            suptitle="ch01 step01: Image I/O, Metadata & Window Layout",
        )

    return {
        "step": "step01",
        "feature": "read_write_and_imshow_window",
        "backend": backend_name(),
        "mimetypes": mime_samples,
        "load_image_metadata": {
            "color_shape": list(load_rgb.shape),
            "gray_shape": list(load_gray.shape),
            "dtype": str(load_rgb.dtype),
            "size_elements": int(load_rgb.size),
            "nbytes": int(load_rgb.nbytes),
        },
        "lena_metadata": {
            "color_shape": list(lena_rgb.shape),
            "gray_shape": list(lena_gray.shape),
            "mean_gray": round(float(lena_gray.mean()), 2),
        },
        "png_lossless_verified": png_lossless,
        "jpg_q90_mae": round(jpg_mae, 4),
        "saved_png": str(png_path.relative_to(_REPO_ROOT)),
        "saved_jpg": str(jpg_path.relative_to(_REPO_ROOT)),
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step01: Read/Write & Window", run_step())

"""ch00 Expert: 보간법 리사이즈, 도형·텍스트 오버레이, 로고 Bitwise 합성, 비디오 키프레임 추출."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field

from shared.cv_backend import backend_name, get_cv2, save_comparison_grid
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import inspect_video_stream, load_sample_image


class MatStreamConfig(BaseModel):
    seed: int = 42
    target_size: int = Field(default=256, ge=64, le=512)
    logo_size: int = Field(default=64, ge=16, le=128)
    video_name: str = "roadway_01.mp4"
    sample_keyframes: int = Field(default=3, ge=1, le=5)


def _resize_rgb(img: np.ndarray, size_hw: tuple[int, int], nearest: bool = False) -> np.ndarray:
    cv2 = get_cv2()
    h, w = size_hw
    if cv2 is not None:
        interp = cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR
        return cv2.resize(img, (w, h), interpolation=interp)
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.BILINEAR
    return np.asarray(Image.fromarray(img).resize((w, h), resample), dtype=np.uint8)


def _overlay_logo_bitwise(bg_rgb: np.ndarray, logo_rgb: np.ndarray, logo_size: int) -> tuple[np.ndarray, float]:
    """기존 etc/legacy_scripts/basic/08.bitwise_overlap.py 로고 마스크 합성."""
    out = bg_rgb.copy()
    logo_rs = _resize_rgb(logo_rgb, (logo_size, logo_size), nearest=False)
    roi = out[10 : 10 + logo_size, 10 : 10 + logo_size]

    cv2 = get_cv2()
    if cv2 is not None:
        logo_gray = cv2.cvtColor(logo_rs, cv2.COLOR_RGB2GRAY)
        dark_bg = float(logo_gray[0, 0]) < 128.0
        if dark_bg:
            _, mask = cv2.threshold(logo_gray, 20, 255, cv2.THRESH_BINARY)
        else:
            _, mask = cv2.threshold(logo_gray, 240, 255, cv2.THRESH_BINARY_INV)
        mask_inv = cv2.bitwise_not(mask)
        bg_part = cv2.bitwise_and(roi, roi, mask=mask_inv)
        fg_part = cv2.bitwise_and(logo_rs, logo_rs, mask=mask)
        out[10 : 10 + logo_size, 10 : 10 + logo_size] = cv2.add(bg_part, fg_part)
    else:
        logo_gray = logo_rs.mean(axis=2)
        dark_bg = float(logo_gray[0, 0]) < 128.0
        mask = (logo_gray > 20.0) if dark_bg else (logo_gray < 240.0)
        roi[mask] = logo_rs[mask]
        out[10 : 10 + logo_size, 10 : 10 + logo_size] = roi

    mask_ratio = float(np.mean(mask > 0))
    return out, mask_ratio


def _draw_annotations(img_rgb: np.ndarray) -> np.ndarray:
    """도형·바운딩박스·라벨 텍스트 오버레이 (DrawLines_RectanglesCircles_Text.py)."""
    canvas = img_rgb.copy()
    cv2 = get_cv2()
    h, w = canvas.shape[:2]
    if cv2 is not None:
        cv2.rectangle(canvas, (w // 4, h // 4), (3 * w // 4, 3 * h // 4), (40, 220, 120), 2)
        cv2.circle(canvas, (w // 2, h // 2), 26, (255, 190, 40), 2)
        cv2.line(canvas, (0, h // 2), (w - 1, h // 2), (100, 180, 255), 1)
        cv2.putText(canvas, "ROI Mat", (w // 4 + 4, h // 4 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 220, 120), 1)
        return canvas

    pil = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil)
    draw.rectangle([w // 4, h // 4, 3 * w // 4, 3 * h // 4], outline=(40, 220, 120), width=2)
    draw.ellipse([w // 2 - 26, h // 2 - 26, w // 2 + 26, h // 2 + 26], outline=(255, 190, 40), width=2)
    draw.line([(0, h // 2), (w - 1, h // 2)], fill=(100, 180, 255), width=1)
    draw.text((w // 4 + 4, max(0, h // 4 - 14)), "ROI Mat", fill=(40, 220, 120))
    return np.asarray(pil, dtype=np.uint8)


def run_expert(config: MatStreamConfig | None = None) -> dict:
    cfg = config or MatStreamConfig()
    seed_everything(cfg.seed)
    with measure_latency() as timer:
        lena = load_sample_image("lena.png")
        logo = load_sample_image("opencv_logo.png")

        lena_std = _resize_rgb(lena, (cfg.target_size, cfg.target_size), nearest=False)
        tiny = _resize_rgb(lena_std, (cfg.target_size // 4, cfg.target_size // 4), nearest=True)
        nn_up = _resize_rgb(tiny, (cfg.target_size, cfg.target_size), nearest=True)
        lin_up = _resize_rgb(tiny, (cfg.target_size, cfg.target_size), nearest=False)
        interp_mae = float(np.mean(np.abs(nn_up.astype(np.float32) - lin_up.astype(np.float32))))

        composed, logo_mask_ratio = _overlay_logo_bitwise(lena_std, logo, cfg.logo_size)
        annotated = _draw_annotations(composed)

        stream = inspect_video_stream(cfg.video_name, sample_count=cfg.sample_keyframes)
        kf0 = _resize_rgb(stream["frames_rgb"][0], (cfg.target_size, cfg.target_size))

        out_path = save_comparison_grid(
            [lena_std, nn_up, lin_up, composed, annotated, kf0],
            ["Lena Base", "INTER_NEAREST", "INTER_LINEAR", "Bitwise Logo", "ROI Annotated", "Video Keyframe 0"],
            "ch00_opencv_mat_bitwise_grid.png",
        )

    return {
        "mode": "expert",
        "backend": backend_name(),
        "stream_backend": stream["backend"],
        "target_size": cfg.target_size,
        "interp_nn_vs_linear_mae": round(interp_mae, 3),
        "logo_mask_coverage": round(logo_mask_ratio, 4),
        "video_props": {
            "path": stream["path"],
            "fps": stream["fps"],
            "frame_count": stream["frame_count"],
            "width": stream["width"],
            "height": stream["height"],
        },
        "saved_preview": str(out_path.relative_to(_REPO_ROOT)),
        "latency_ms": round(timer["elapsed_ms"], 3),
    }


if __name__ == "__main__":
    print_report("ch00 Expert", run_expert())

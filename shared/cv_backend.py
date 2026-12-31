"""OpenCV hybrid bridge and comparison visualization helpers for learn_opencv.

Uses OpenCV (``cv2``) when installed (e.g. inside ``part2_dl_app``), and
transparently falls back to NumPy/SciPy/Pillow so every chapter runs in
minimal offline environments as well.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

try:
    import cv2 as _cv2  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional in offline minimal venv
    _cv2 = None

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "data" / "outputs"


def has_cv2() -> bool:
    """Return True when opencv-python / opencv-python-headless is available."""
    return _cv2 is not None


def get_cv2():
    """Return imported cv2 module or None."""
    return _cv2


def backend_name() -> str:
    """Return active backend label for reporting."""
    return f"opencv-{getattr(_cv2, '__version__', 'unknown')}" if _cv2 is not None else "numpy-scipy-pillow"


def _to_rgb_uint8(arr: np.ndarray) -> np.ndarray:
    a = np.asarray(arr)
    if a.dtype == np.bool_:
        a = a.astype(np.uint8) * 255
    elif np.issubdtype(a.dtype, np.floating):
        mx = float(np.nanmax(a)) if a.size else 1.0
        mn = float(np.nanmin(a)) if a.size else 0.0
        if mn >= -1e-5 and mx <= 1.05:
            a = np.clip(a * 255.0, 0, 255).astype(np.uint8)
        elif mx > mn:
            a = np.clip((a - mn) / (mx - mn) * 255.0, 0, 255).astype(np.uint8)
        else:
            a = np.zeros_like(a, dtype=np.uint8)
    else:
        a = np.clip(a, 0, 255).astype(np.uint8)

    if a.ndim == 2:
        return np.stack([a, a, a], axis=-1)
    if a.ndim == 3 and a.shape[2] == 1:
        return np.repeat(a, 3, axis=2)
    if a.ndim == 3 and a.shape[2] >= 3:
        return a[..., :3]
    raise ValueError(f"Unsupported image shape for visualization: {a.shape}")


def save_comparison_grid(
    images: list[np.ndarray],
    titles: list[str],
    out_name: str,
    tile_size: tuple[int, int] = (192, 192),
) -> Path:
    """Save horizontal before/after comparison grid PNG under data/outputs/."""
    if len(images) != len(titles):
        raise ValueError("images and titles must have the same length")
    if not images:
        raise ValueError("images must not be empty")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tw, th = tile_size
    header_h = 26
    pad = 8
    n = len(images)
    canvas_w = n * tw + (n + 1) * pad
    canvas_h = th + header_h + 2 * pad

    canvas = Image.new("RGB", (canvas_w, canvas_h), color=(24, 28, 36))
    draw = ImageDraw.Draw(canvas)

    for idx, (img_arr, title) in enumerate(zip(images, titles)):
        rgb = _to_rgb_uint8(img_arr)
        tile = Image.fromarray(rgb).resize((tw, th), Image.Resampling.BILINEAR)
        x0 = pad + idx * (tw + pad)
        y0 = pad + header_h
        canvas.paste(tile, (x0, y0))
        draw.rectangle([x0 - 1, y0 - 1, x0 + tw, y0 + th], outline=(90, 102, 120), width=1)
        draw.text((x0 + 4, pad + 6), title[:26], fill=(235, 240, 248))

    out_path = OUTPUT_DIR / out_name
    canvas.save(out_path, format="PNG")
    return out_path

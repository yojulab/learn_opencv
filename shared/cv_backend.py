"""OpenCV hybrid bridge and active GUI/file visualization helpers.

- Uses OpenCV (``cv2``) and ``matplotlib`` when installed (e.g. ``part2_dl_app``).
- Safely probes ``DISPLAY`` (Windows VcXsrv ``host.docker.internal:0.0`` or WSLg ``:0``)
  so ``cv2.imshow()`` pops up automatically when an X11 server is reachable and
  never crashes with Qt/XCB aborts in headless or pytest environments.
- Transparently falls back to NumPy/SciPy/Pillow in minimal offline venvs.
"""

from __future__ import annotations

import os
import socket
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

try:
    import cv2 as _cv2  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional in minimal venv
    _cv2 = None

try:
    import matplotlib  # type: ignore[import-not-found]

    matplotlib.use("Agg", force=False)
    import matplotlib.pyplot as _plt  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional in minimal venv
    _plt = None

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "data" / "outputs"
_GUI_PROBE_CACHE: bool | None = None


def has_cv2() -> bool:
    """OpenCV(cv2) 설치 여부를 반환합니다."""
    return _cv2 is not None


def get_cv2():
    """설치된 cv2 모듈(또는 미설치 시 None)을 반환합니다."""
    return _cv2


def has_matplotlib() -> bool:
    """Matplotlib 설치 여부를 반환합니다."""
    return _plt is not None


def backend_name() -> str:
    """현재 활성 백엔드 이름을 반환합니다."""
    return f"opencv-{getattr(_cv2, '__version__', 'unknown')}" if _cv2 is not None else "numpy-scipy-pillow"


def can_use_gui_display(refresh: bool = False) -> bool:
    """X11 디스플레이(Windows VcXsrv / WSLg / Linux) 연결 가능 여부를 안전하게 확인합니다."""
    global _GUI_PROBE_CACHE
    if os.getenv("PYTEST_CURRENT_TEST"):
        return False
    mode = os.getenv("LECTURE_VISUAL_MODE", "auto").strip().lower()
    if mode in {"off", "0", "false", "headless", "save"}:
        return False
    if _GUI_PROBE_CACHE is not None and not refresh:
        return _GUI_PROBE_CACHE

    disp = os.getenv("DISPLAY", "").strip()
    if not disp:
        _GUI_PROBE_CACHE = False
        return False

    try:
        host, rest = disp.split(":", 1)
        disp_num = int(rest.split(".", 1)[0])
        if not host:
            # 로컬 유닉스 소켓 (WSLg / Linux / XQuartz)
            ok = Path(f"/tmp/.X11-unix/X{disp_num}").exists()
        else:
            # 원격 TCP X11 서버 (Windows VcXsrv: host.docker.internal:0.0 -> port 6000)
            with socket.create_connection((host, 6000 + disp_num), timeout=0.15):
                ok = True
    except (OSError, ValueError):
        ok = False

    _GUI_PROBE_CACHE = ok
    return ok


def _to_rgb_uint8(arr: np.ndarray) -> np.ndarray:
    """임의의 2D/3D 수치 또는 bool 배열을 uint8 RGB(H, W, 3)로 정규화합니다."""
    a = np.asarray(arr)
    if a.dtype == np.bool_:
        a = a.astype(np.uint8) * 255
    elif a.dtype == np.uint16:
        lo, hi = np.percentile(a, [1.0, 99.0])
        a = np.clip((a.astype(np.float32) - lo) / max(hi - lo, 1.0) * 255.0, 0, 255).astype(np.uint8)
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


def _maybe_imshow_rgb(win_title: str, rgb: np.ndarray, wait_ms: int | None = None) -> bool:
    """GUI 디스플레이가 활성화된 경우 cv2.imshow()로 창을 표시합니다."""
    if not can_use_gui_display() or _cv2 is None or not hasattr(_cv2, "imshow"):
        return False
    delay = int(os.getenv("LECTURE_WAITKEY_MS", "1500")) if wait_ms is None else int(wait_ms)
    try:
        _cv2.imshow(win_title, np.ascontiguousarray(rgb[..., ::-1]))
        _cv2.waitKey(delay)
        _cv2.destroyAllWindows()
        return True
    except Exception:
        return False


def show_image(
    win_title: str,
    image: np.ndarray,
    out_name: str | None = None,
    wait_ms: int | None = None,
) -> dict[str, Any]:
    """이미지를 data/outputs/에 저장하고, X11 디스플레이 연결 시 cv2.imshow() 창으로 표시합니다."""
    rgb = _to_rgb_uint8(image)
    out_path: Path | None = None
    if out_name:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        out_path = OUTPUT_DIR / out_name
        if _cv2 is not None:
            _cv2.imwrite(str(out_path), np.ascontiguousarray(rgb[..., ::-1]))
        else:
            Image.fromarray(rgb).save(out_path, format="PNG")

    displayed = _maybe_imshow_rgb(win_title, rgb, wait_ms=wait_ms)
    return {
        "saved_path": str(out_path.relative_to(REPO_ROOT)) if out_path is not None else None,
        "displayed_gui": displayed,
        "backend": backend_name(),
    }


def _render_simple_chart_rgb(values: list[float], kind: str = "bar", size_hw: tuple[int, int] = (192, 240)) -> np.ndarray:
    """matplotlib 미설치 환경용 경량 막대/꺾은선 차트 RGB 캔버스."""
    h, w = size_hw
    canvas = Image.new("RGB", (w, h), color=(250, 250, 252))
    draw = ImageDraw.Draw(canvas)
    if not values:
        return np.asarray(canvas, dtype=np.uint8)
    arr = np.asarray(values, dtype=np.float32)
    mx = max(float(arr.max()), 1e-6)
    pad = 16
    plot_w, plot_h = w - 2 * pad, h - 2 * pad
    draw.line([(pad, h - pad), (w - pad, h - pad)], fill=(90, 96, 108), width=1)
    draw.line([(pad, pad), (pad, h - pad)], fill=(90, 96, 108), width=1)
    if kind == "line":
        pts = [
            (pad + i * plot_w / max(len(arr) - 1, 1), h - pad - (float(v) / mx) * plot_h)
            for i, v in enumerate(arr)
        ]
        if len(pts) >= 2:
            draw.line(pts, fill=(36, 110, 210), width=2)
    else:
        bar_w = max(1.0, plot_w / max(len(arr), 1))
        for i, v in enumerate(arr):
            x0 = pad + i * bar_w
            x1 = x0 + max(1.0, bar_w - 0.5)
            y0 = h - pad - (float(v) / mx) * plot_h
            draw.rectangle([x0, y0, x1, h - pad], fill=(56, 128, 224))
    return np.asarray(canvas, dtype=np.uint8)


def save_comparison_grid(
    images: list[np.ndarray],
    titles: list[str],
    out_name: str,
    tile_size: tuple[int, int] = (192, 192),
    show_gui: bool = False,
) -> Path:
    """여러 영상을 가로 비교 그리드 PNG로 data/outputs/에 저장합니다."""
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
    if show_gui:
        _maybe_imshow_rgb(out_name, np.asarray(canvas, dtype=np.uint8))
    return out_path


def plot_and_show_panels(
    panels: list[dict[str, Any]],
    out_name: str,
    suptitle: str = "",
    wait_ms: int | None = None,
) -> Path:
    """이미지·히스토그램·곡선 패널을 matplotlib(또는 Pillow 폴백)으로 저장하고 가능 시 imshow()로 띄웁니다."""
    if not panels:
        raise ValueError("panels must not be empty")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / out_name

    if _plt is not None:
        n = len(panels)
        cols = min(3, n)
        rows = (n + cols - 1) // cols
        fig, axes = _plt.subplots(rows, cols, figsize=(4.2 * cols, 3.6 * rows), squeeze=False)
        for idx, ax in enumerate(axes.flat):
            if idx >= n:
                ax.axis("off")
                continue
            p = panels[idx]
            ax.set_title(str(p.get("title", "")), fontsize=10)
            if "hist_gray" in p:
                g = np.asarray(p["hist_gray"]).ravel()
                ax.hist(g, bins=64, range=(0, 255), color="#3b82f6", alpha=0.85)
                ax.set_xlim(0, 255)
                ax.grid(alpha=0.25)
            elif "y" in p:
                ys = list(p["y"])
                xs = list(p.get("x", list(range(len(ys)))))
                if p.get("kind", "bar") == "line":
                    ax.plot(xs, ys, color="#2563eb", linewidth=2)
                else:
                    ax.bar(xs, ys, color="#3b82f6", alpha=0.85)
                ax.grid(alpha=0.25)
            elif "image" in p:
                img = np.asarray(p["image"])
                if img.ndim == 2:
                    ax.imshow(img, cmap=p.get("cmap", "gray"))
                else:
                    ax.imshow(_to_rgb_uint8(img))
                ax.axis("off")
        if suptitle:
            fig.suptitle(suptitle, fontsize=12)
        fig.tight_layout()
        fig.savefig(out_path, dpi=110)
        _plt.close(fig)
        if can_use_gui_display():
            saved_rgb = np.asarray(Image.open(out_path).convert("RGB"), dtype=np.uint8)
            _maybe_imshow_rgb(suptitle or out_name, saved_rgb, wait_ms=wait_ms)
        return out_path

    # matplotlib 미설치 최소 환경 폴백: 이미지·차트 패널을 Pillow 그리드로 합성
    imgs: list[np.ndarray] = []
    titles: list[str] = []
    for p in panels:
        titles.append(str(p.get("title", "")))
        if "hist_gray" in p:
            hist, _ = np.histogram(np.asarray(p["hist_gray"]).ravel(), bins=64, range=(0, 255))
            imgs.append(_render_simple_chart_rgb(hist.tolist(), kind="bar"))
        elif "y" in p:
            imgs.append(_render_simple_chart_rgb([float(v) for v in p["y"]], kind=str(p.get("kind", "bar"))))
        else:
            imgs.append(_to_rgb_uint8(p["image"]))
    return save_comparison_grid(imgs, titles, out_name, show_gui=True)

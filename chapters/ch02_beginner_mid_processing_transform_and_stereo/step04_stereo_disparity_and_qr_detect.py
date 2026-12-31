"""step04: 스테레오 블록 매칭 깊이맵(Disparity) 생성과 QR 코드 검출 시각화.

[학습 목표]
- 좌/우 스테레오 영상(`tsukuba_L.png`, `Tsukuba_R.png`)의 시차(Disparity)가 물체 깊이($Z \\propto 1/d$)에 반비례함을 이해합니다.
- `cv2.StereoBM_create(numDisparities=16, blockSize=15)` 또는 SciPy `uniform_filter` 기반 SAD(Sum of Absolute Differences) 블록 매칭으로 시차 깊이맵을 계산합니다.
- `qr_01.png`에서 `cv2.QRCodeDetector` 또는 `1:1:3:1:1` 파인더 패턴 스캔으로 QR 코드 영역을 검출·크롭해 시각화합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/basic/DepthMapfromStereoImages.py`
- `etc/legacy_scripts/detection/15 QR codes detector and recognizer.py`
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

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


def _compute_stereo_disparity(left_gray: np.ndarray, right_gray: np.ndarray, num_disp: int = 16, block_size: int = 15) -> np.ndarray:
    """OpenCV StereoBM 또는 SciPy SAD 블록 매칭으로 시차맵(Disparity Map)을 계산합니다."""
    cv2 = get_cv2()
    if cv2 is not None:
        stereo = cv2.StereoBM_create(numDisparities=num_disp, blockSize=block_size)
        raw_disp = stereo.compute(left_gray, right_gray)
        # OpenCV StereoBM은 16배 고정소수점 반환 -> 실수 시차로 변환
        return np.maximum(raw_disp.astype(np.float32) / 16.0, 0.0)

    # NumPy/SciPy 고속 벡터화 SAD 블록 매칭 (d ∈ [0, num_disp))
    lf = left_gray.astype(np.float32)
    rf = right_gray.astype(np.float32)
    h, w = lf.shape
    sad_stack = np.full((num_disp, h, w), 1e9, dtype=np.float32)
    for d in range(num_disp):
        if d == 0:
            diff = np.abs(lf - rf)
        else:
            diff = np.zeros_like(lf)
            diff[:, d:] = np.abs(lf[:, d:] - rf[:, : w - d])
            diff[:, :d] = 255.0
        sad_stack[d] = ndimage.uniform_filter(diff, size=min(block_size, 11), mode="nearest")
    return np.argmin(sad_stack, axis=0).astype(np.float32)


def _colorize_disparity(disp: np.ndarray) -> np.ndarray:
    """실수 시차맵을 직관적인 컬러맵(근거리=적황색, 원거리=청색) RGB 이미지로 변환합니다."""
    mx = max(float(np.percentile(disp, 99.0)), 1.0)
    norm = np.clip((disp / mx) * 255.0, 0, 255).astype(np.uint8)
    cv2 = get_cv2()
    if cv2 is not None:
        bgr = cv2.applyColorMap(norm, cv2.COLORMAP_TURBO if hasattr(cv2, "COLORMAP_TURBO") else cv2.COLORMAP_JET)
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    # 경량 pseudo-heatmap (R=norm, G=sin-bell, B=255-norm)
    r = norm
    g = (255 - np.abs(norm.astype(np.int16) - 128) * 2).clip(0, 255).astype(np.uint8)
    b = (255 - norm).astype(np.uint8)
    return np.stack([r, g, b], axis=-1)


def _detect_qr_region(qr_rgb: np.ndarray) -> tuple[bool, str, list[list[float]], np.ndarray, np.ndarray]:
    """qr_01.png에서 QR 코드를 검출하고 바운딩 박스/코너 및 크롭 영역을 반환합니다."""
    h_orig, w_orig = qr_rgb.shape[:2]
    cv2 = get_cv2()
    if cv2 is not None:
        det = cv2.QRCodeDetector()
        text, pts, _ = det.detectAndDecode(cv2.cvtColor(qr_rgb, cv2.COLOR_RGB2BGR))
        if pts is not None and len(pts) > 0:
            poly = pts.reshape(-1, 2).astype(np.float32)
            vis = qr_rgb.copy()
            cv2.polylines(vis, [poly.astype(np.int32).reshape(-1, 1, 2)], True, (40, 230, 120), 6)
            x1 = max(0, int(poly[:, 0].min()) - 15)
            y1 = max(0, int(poly[:, 1].min()) - 15)
            x2 = min(w_orig, int(poly[:, 0].max()) + 15)
            y2 = min(h_orig, int(poly[:, 1].max()) + 15)
            crop = qr_rgb[y1:y2, x1:x2]
            return True, str(text), [[round(float(x), 1), round(float(y), 1)] for x, y in poly], vis, crop

    # NumPy/SciPy 1:1:3:1:1 파인더 패턴 비율 스캔 폴백 (고속 처리를 위해 1/3 축소 후 좌표 복원)
    scale = 3.0
    sw, sh = max(64, int(round(w_orig / scale))), max(64, int(round(h_orig / scale)))
    small_gray = np.asarray(Image.fromarray(_to_gray(qr_rgb)).resize((sw, sh), Image.Resampling.BILINEAR), dtype=np.uint8)
    hist, _ = np.histogram(small_gray.ravel(), bins=256, range=(0, 256))
    hist = hist.astype(np.float64)
    w0 = np.cumsum(hist)
    m0 = np.cumsum(hist * np.arange(256, dtype=np.float64))
    denom = w0 * (float(small_gray.size) - w0)
    var = np.where(denom > 0.0, ((m0[-1] * w0 - m0 * float(small_gray.size)) ** 2) / np.maximum(denom, 1.0), 0.0)
    bw = small_gray < int(np.argmax(var))

    hits: list[tuple[float, float]] = []
    for y in range(0, sh, 2):
        row = bw[y]
        edges = np.flatnonzero(np.diff(np.concatenate(([~row[0]], row, [~row[-1]]))))
        lens = np.diff(edges)
        vals = row[edges[:-1]]
        for k in range(len(lens) - 4):
            if vals[k]:
                a, b, c, d, e = lens[k : k + 5]
                u = (a + b + c + d + e) / 7.0
                if (
                    u >= 1.5
                    and abs(a - u) < 0.6 * u
                    and abs(b - u) < 0.6 * u
                    and abs(c - 3.0 * u) < 1.5 * u
                    and abs(d - u) < 0.6 * u
                    and abs(e - u) < 0.6 * u
                ):
                    cx = float(edges[k] + a + b + 0.5 * c)
                    hits.append((cx * scale, float(y) * scale))

    if hits:
        xs = [p[0] for p in hits]
        ys = [p[1] for p in hits]
        pad = 45.0
        x1 = max(0.0, min(xs) - pad)
        y1 = max(0.0, min(ys) - pad)
        x2 = min(float(w_orig - 1), max(xs) + pad)
        y2 = min(float(h_orig - 1), max(ys) + pad)
        poly = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
        detected = True
    else:
        poly = [[0.0, 0.0], [float(w_orig - 1), 0.0], [float(w_orig - 1), float(h_orig - 1)], [0.0, float(h_orig - 1)]]
        x1, y1, x2, y2 = 0.0, 0.0, float(w_orig), float(h_orig)
        detected = False

    pil = Image.fromarray(qr_rgb.copy())
    draw = ImageDraw.Draw(pil)
    draw.polygon([(p[0], p[1]) for p in poly], outline=(40, 230, 120), width=6)
    vis = np.asarray(pil, dtype=np.uint8)
    crop = qr_rgb[int(y1) : int(y2), int(x1) : int(x2)]
    return detected, "", [[round(p[0], 1), round(p[1], 1)] for p in poly], vis, crop


def run_step() -> dict:
    """Tsukuba 스테레오 깊이맵 계산 및 qr_01.png QR 코드 검출 시각화를 실행합니다."""
    seed_everything(42)
    with measure_latency("ch02_step04_stereo_disparity_and_qr_detect") as timer:
        # [1단계] Tsukuba 좌/우 스테레오 영상 로드 & 시차(Disparity) 계산
        tsukuba_l = _to_gray(load_sample_image("tsukuba_L.png", as_bgr=False))
        tsukuba_r = _to_gray(load_sample_image("Tsukuba_R.png", as_bgr=False))
        disp = _compute_stereo_disparity(tsukuba_l, tsukuba_r, num_disp=16, block_size=15)
        disp_color = _colorize_disparity(disp)

        # [2단계] qr_01.png QR 코드 검출 및 영역 크롭
        qr_rgb = load_sample_image("qr_01.png", as_bgr=False)
        qr_detected, qr_text, qr_corners, qr_vis, qr_crop = _detect_qr_region(qr_rgb)

        gui_info = show_image(
            "ch02 step04: Stereo Disparity Map",
            disp_color,
            out_name="ch02_step04_stereo_disparity.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": "tsukuba_L.png (Left Camera)", "image": tsukuba_l},
                {"title": f"Stereo Disparity (mean={disp.mean():.2f}px)", "image": disp_color},
                {"title": "qr_01.png Detected QR Region", "image": qr_vis},
                {"title": f"Cropped QR {list(qr_crop.shape[:2])}", "image": qr_crop},
            ],
            out_name="ch02_step04_stereo_and_qr.png",
            suptitle="ch02 step04: Stereo Disparity Depth Map & QR Detection",
        )

    return {
        "step": "step04",
        "feature": "stereo_disparity_and_qr_detect",
        "backend": backend_name(),
        "disparity_shape": list(disp.shape),
        "disparity_min_max_mean": [
            round(float(disp.min()), 2),
            round(float(disp.max()), 2),
            round(float(disp.mean()), 2),
        ],
        "qr_detected": qr_detected,
        "qr_decoded_text": qr_text,
        "qr_corners": qr_corners,
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step04: Stereo Disparity & QR Detect", run_step())

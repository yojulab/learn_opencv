"""step03: 이동·회전 아핀 변환(Affine)과 4코너 투시 변환(Perspective) 문서 스캐너 정면 보정.

[학습 목표]
- `cashreceipt.png`에 대해 이동(Translation) + 회전(Rotation) 2x3 아핀 변환 행렬을 적용합니다.
- `namecard_01.jpg`에서 문서 외곽 사각형 4코너를 검출하고 `sum`/`diff` 기준으로 `[좌상, 우상, 좌하, 우하]` 순서를 정렬(`reorder`)합니다.
- `cv2.getPerspectiveTransform` + `cv2.warpPerspective` (미설치 시 DLT 8x8 선형 해법 + `scipy.ndimage.map_coordinates` 역매핑 폴백)로 찌그러진 명함을 정면 직사각형으로 보정합니다.

[레거시 통합 출처]
- `etc/legacy_scripts/processing/ShiftingRotatingImage.py`
- `etc/legacy_scripts/processing/AffinePerspectiveTransformations.py`
- `etc/legacy_scripts/detection/CreateDocumentWithScanner.py`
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


def _resize_rgb(img: np.ndarray, wh: tuple[int, int]) -> np.ndarray:
    w, h = wh
    cv2 = get_cv2()
    if cv2 is not None:
        return cv2.resize(img, (w, h))
    return np.asarray(Image.fromarray(img).resize((w, h), Image.Resampling.BILINEAR), dtype=np.uint8)


def _apply_affine_rotate_shift(rgb: np.ndarray, angle_deg: float = 12.0, tx: float = 22.0, ty: float = -14.0) -> tuple[np.ndarray, list[list[float]]]:
    """2x3 아핀 회전+이동 변환을 적용합니다."""
    h, w = rgb.shape[:2]
    cv2 = get_cv2()
    cx, cy = w * 0.5, h * 0.5
    if cv2 is not None:
        mat = cv2.getRotationMatrix2D((cx, cy), angle_deg, 0.88)
        mat[0, 2] += tx
        mat[1, 2] += ty
        warped = cv2.warpAffine(rgb, mat, (w, h), borderValue=(28, 32, 40))
        return warped, [[round(float(v), 4) for v in row] for row in mat]

    # NumPy/SciPy 역방향 아핀 매핑: (y_in, x_in) = R^-1 @ (y_out - c - t) + c
    theta = np.deg2rad(-angle_deg)  # OpenCV 회전 부호(+반시계) 일치
    scale = 0.88
    cos_a, sin_a = scale * np.cos(theta), scale * np.sin(theta)
    mat_xy = np.array(
        [
            [cos_a, -sin_a, cx - cos_a * cx + sin_a * cy + tx],
            [sin_a, cos_a, cy - sin_a * cx - cos_a * cy + ty],
        ],
        dtype=np.float64,
    )
    a_inv = np.linalg.inv(mat_xy[:, :2])
    b_vec = mat_xy[:, 2]
    # map (y, x) axes
    mat_yx = np.array([[a_inv[1, 1], a_inv[1, 0]], [a_inv[0, 1], a_inv[0, 0]]], dtype=np.float64)
    offset_yx = np.array([-(a_inv[1, 0] * b_vec[0] + a_inv[1, 1] * b_vec[1]), -(a_inv[0, 0] * b_vec[0] + a_inv[0, 1] * b_vec[1])])
    out = np.zeros_like(rgb)
    for ch in range(3):
        out[..., ch] = np.clip(
            ndimage.affine_transform(rgb[..., ch].astype(np.float32), mat_yx, offset=offset_yx, order=1, mode="constant", cval=30.0),
            0,
            255,
        ).astype(np.uint8)
    return out, [[round(float(v), 4) for v in row] for row in mat_xy]


def reorder_quad_points(pts: np.ndarray) -> np.ndarray:
    """CreateDocumentWithScanner.py의 reorder(): 4점을 [좌상, 우상, 좌하, 우하] 순으로 정렬합니다."""
    pts4 = np.asarray(pts, dtype=np.float32).reshape((4, 2))
    ordered = np.zeros((4, 2), dtype=np.float32)
    s = pts4.sum(axis=1)
    d = np.diff(pts4, axis=1).ravel()
    ordered[0] = pts4[np.argmin(s)]   # Top-Left (x+y 최소)
    ordered[3] = pts4[np.argmax(s)]   # Bottom-Right (x+y 최대)
    ordered[1] = pts4[np.argmin(d)]   # Top-Right (y-x 최소)
    ordered[2] = pts4[np.argmax(d)]   # Bottom-Left (y-x 최대)
    return ordered


def _detect_card_corners(rgb: np.ndarray) -> np.ndarray:
    """namecard_01.jpg에서 명함의 4개 꼭짓점(TL, TR, BL, BR)을 검출합니다."""
    h, w = rgb.shape[:2]
    cv2 = get_cv2()
    if cv2 is not None:
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 1)
        # 밝은 명함 영역 분리(Otsu) + Canny 병용으로 안정적 외곽 사각형 추출
        _, mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        best_quad = None
        best_area = 0.0
        for cnt in contours:
            area = float(cv2.contourArea(cnt))
            if area > 0.1 * w * h:
                peri = cv2.arcLength(cnt, True)
                approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
                if len(approx) == 4 and area > best_area:
                    best_quad = approx.reshape(4, 2)
                    best_area = area
        if best_quad is not None:
            return reorder_quad_points(best_quad)

    # SciPy 폴백: Otsu 이진화 최대 연결 요소 경계 픽셀에서 (x+y), (y-x) 극값 4점 추출
    gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    hist, _ = np.histogram(gray.ravel(), bins=256, range=(0, 256))
    hist = hist.astype(np.float64)
    total = float(gray.size)
    w0 = np.cumsum(hist)
    m0 = np.cumsum(hist * np.arange(256, dtype=np.float64))
    denom = w0 * (total - w0)
    var = np.where(denom > 0.0, ((m0[-1] * w0 - m0 * total) ** 2) / np.maximum(denom, 1.0), 0.0)
    otsu_t = float(np.argmax(var))

    mask = ndimage.binary_fill_holes(gray > otsu_t)
    labeled, num_features = ndimage.label(mask)
    if num_features > 0:
        counts = np.bincount(labeled.ravel())
        counts[0] = 0
        largest_id = int(np.argmax(counts))
        ys, xs = np.nonzero(labeled == largest_id)
        if len(xs) > 100:
            pts_xy = np.stack([xs, ys], axis=1).astype(np.float32)
            return reorder_quad_points(
                np.array(
                    [
                        pts_xy[np.argmin(pts_xy.sum(axis=1))],
                        pts_xy[np.argmin(pts_xy[:, 1] - pts_xy[:, 0])],
                        pts_xy[np.argmax(pts_xy[:, 1] - pts_xy[:, 0])],
                        pts_xy[np.argmax(pts_xy.sum(axis=1))],
                    ]
                )
            )

    return reorder_quad_points(np.array([[40, 60], [w - 40, 60], [40, h - 60], [w - 40, h - 60]], dtype=np.float32))


def _solve_homography(src_pts: np.ndarray, dst_pts: np.ndarray) -> np.ndarray:
    """4쌍의 대응점으로부터 3x3 호모그래피 행렬 H (dst = H * src)를 계산합니다."""
    a_rows = []
    b_vals = []
    for (x, y), (u, v) in zip(src_pts, dst_pts):
        a_rows.append([x, y, 1.0, 0.0, 0.0, 0.0, -u * x, -u * y])
        b_vals.append(u)
        a_rows.append([0.0, 0.0, 0.0, x, y, 1.0, -v * x, -v * y])
        b_vals.append(v)
    h8 = np.linalg.solve(np.asarray(a_rows, dtype=np.float64), np.asarray(b_vals, dtype=np.float64))
    return np.array([[h8[0], h8[1], h8[2]], [h8[3], h8[4], h8[5]], [h8[6], h8[7], 1.0]], dtype=np.float64)


def _warp_perspective(rgb: np.ndarray, src_pts: np.ndarray, out_wh: tuple[int, int]) -> tuple[np.ndarray, np.ndarray]:
    """OpenCV warpPerspective 또는 SciPy map_coordinates 역매핑으로 정면 보정 문서를 생성합니다."""
    out_w, out_h = out_wh
    dst_pts = np.array([[0, 0], [out_w - 1, 0], [0, out_h - 1], [out_w - 1, out_h - 1]], dtype=np.float32)
    cv2 = get_cv2()
    if cv2 is not None:
        h_mat = cv2.getPerspectiveTransform(src_pts.astype(np.float32), dst_pts)
        warped = cv2.warpPerspective(rgb, h_mat, (out_w, out_h))
        return warped, h_mat

    h_mat = _solve_homography(src_pts, dst_pts)
    h_inv = np.linalg.inv(h_mat)
    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float64)
    denom = h_inv[2, 0] * xx + h_inv[2, 1] * yy + h_inv[2, 2]
    src_x = (h_inv[0, 0] * xx + h_inv[0, 1] * yy + h_inv[0, 2]) / np.where(np.abs(denom) > 1e-8, denom, 1e-8)
    src_y = (h_inv[1, 0] * xx + h_inv[1, 1] * yy + h_inv[1, 2]) / np.where(np.abs(denom) > 1e-8, denom, 1e-8)
    coords = np.array([src_y, src_x])
    warped = np.stack(
        [
            np.clip(ndimage.map_coordinates(rgb[..., ch].astype(np.float32), coords, order=1, mode="nearest"), 0, 255).astype(
                np.uint8
            )
            for ch in range(3)
        ],
        axis=-1,
    )
    return warped, h_mat


def _draw_corners_overlay(rgb: np.ndarray, corners: np.ndarray) -> np.ndarray:
    """검출된 4개 코너와 외곽선을 시각화합니다."""
    vis = rgb.copy()
    # [TL, TR, BL, BR] -> 폴리곤 연결 순서 [TL, TR, BR, BL]
    poly = [corners[0], corners[1], corners[3], corners[2]]
    cv2 = get_cv2()
    if cv2 is not None:
        pts_i = np.array(poly, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(vis, [pts_i], True, (40, 230, 120), 3)
        for pt in poly:
            cv2.circle(vis, (int(round(pt[0])), int(round(pt[1]))), 7, (255, 70, 70), -1)
        return vis

    pil = Image.fromarray(vis)
    draw = ImageDraw.Draw(pil)
    draw.polygon([(float(p[0]), float(p[1])) for p in poly], outline=(40, 230, 120), width=3)
    for pt in poly:
        x, y = float(pt[0]), float(pt[1])
        draw.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 70, 70))
    return np.asarray(pil, dtype=np.uint8)


def run_step() -> dict:
    """cashreceipt.png 아핀 변환과 namecard_01.jpg 4코너 투시 변환 문서 스캐너를 실행합니다."""
    seed_everything(42)
    with measure_latency("ch02_step03_affine_and_document_scanner_warp") as timer:
        # [1단계] cashreceipt.png 이동+회전 아핀 변환
        receipt = load_sample_image("cashreceipt.png", as_bgr=False)
        receipt_aff, affine_mat = _apply_affine_rotate_shift(receipt, angle_deg=12.0, tx=22.0, ty=-14.0)

        # [2단계] namecard_01.jpg 작업 해상도 정규화(360x480) & 4코너 검출
        card_raw = load_sample_image("namecard_01.jpg", as_bgr=False)
        card = _resize_rgb(card_raw, (360, 480))
        corners = _detect_card_corners(card)
        card_overlay = _draw_corners_overlay(card, corners)

        # [3단계] 투시 변환 정면 보정(warpPerspective / map_coordinates 폴백)
        warped_card, homography = _warp_perspective(card, corners, (320, 420))

        gui_info = show_image(
            "ch02 step03: Warped Namecard Scanner",
            warped_card,
            out_name="ch02_step03_warped_card.png",
        )
        panel_path = plot_and_show_panels(
            [
                {"title": "cashreceipt.png Original", "image": receipt},
                {"title": "Affine Rotated (+12 deg) & Shifted", "image": receipt_aff},
                {"title": "namecard_01.jpg 4-Corner Detection", "image": card_overlay},
                {"title": "Rectified Document (Perspective Warp)", "image": warped_card},
            ],
            out_name="ch02_step03_affine_and_scanner.png",
            suptitle="ch02 step03: Affine Transform & Document Scanner Warp",
        )

    return {
        "step": "step03",
        "feature": "affine_and_document_scanner_warp",
        "backend": backend_name(),
        "affine_matrix": affine_mat,
        "detected_corners_tl_tr_bl_br": [[round(float(v), 1) for v in pt] for pt in corners],
        "warped_shape": list(warped_card.shape),
        "homography_det": round(float(np.linalg.det(homography)), 6),
        "gui_info": gui_info,
        "visual_output": str(panel_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step03: Affine & Document Scanner", run_step())

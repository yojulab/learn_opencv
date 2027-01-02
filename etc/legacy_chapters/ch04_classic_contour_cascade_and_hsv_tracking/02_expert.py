"""ch01 Expert: Contour 다각형 도형 분류, 도로 차선 ROI+HoughP, Haar 얼굴, MeanShift/CamShift 추적."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field
from scipy.ndimage import binary_erosion, label, sobel

from shared.cv_backend import backend_name, get_cv2, save_comparison_grid
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import (
    HAAR_DIR,
    inspect_video_stream,
    load_conveyor_mot_frames,
    load_sample_image,
)


class FoundationDetectionConfig(BaseModel):
    seed: int = 42
    min_shape_area: int = Field(default=350, ge=50)
    haar_scale_factor: float = Field(default=1.1, gt=1.01, le=1.5)
    haar_min_neighbors: int = Field(default=4, ge=1)
    meanshift_iters: int = Field(default=5, ge=1, le=20)


def _classify_contours(shapes_rgb: np.ndarray, min_area: int) -> tuple[np.ndarray, dict[str, int]]:
    """기존 DetectShapesOfObjectsWithContour_01..03.py: 다각형 꼭짓점/원형도 분류."""
    cv2 = get_cv2()
    vis = shapes_rgb.copy()
    counts = {"triangle": 0, "rectangle": 0, "circle": 0, "other": 0}

    if cv2 is not None:
        gray = cv2.cvtColor(shapes_rgb, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:
            area = cv2.contourArea(c)
            if area < min_area:
                continue
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.03 * peri, True)
            v = len(approx)
            if v == 3:
                name = "triangle"
            elif v == 4:
                name = "rectangle"
            elif v > 4:
                name = "circle"
            else:
                name = "other"
            counts[name] += 1
            x, y, w, h = cv2.boundingRect(approx)
            cv2.rectangle(vis, (x, y), (x + w, y + h), (30, 210, 90), 2)
            cv2.putText(vis, name[:4].upper(), (x, max(12, y - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20, 40, 200), 1)
        return vis, counts

    gray = shapes_rgb.mean(axis=2)
    mask = gray < 235.0
    labeled, n = label(mask)
    pil = Image.fromarray(vis)
    draw = ImageDraw.Draw(pil)
    for cid in range(1, n + 1):
        comp = labeled == cid
        area = int(comp.sum())
        if area < min_area:
            continue
        ys, xs = np.where(comp)
        boundary = comp & ~binary_erosion(comp, np.ones((3, 3)))
        perim = max(float(boundary.sum()), 1.0)
        circ = 4.0 * np.pi * area / (perim * perim)
        fill_ratio = area / max(float((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1)), 1.0)
        if circ > 0.78:
            name = "circle"
        elif fill_ratio > 0.78:
            name = "rectangle"
        else:
            name = "triangle"
        counts[name] += 1
        draw.rectangle([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], outline=(30, 210, 90), width=2)
    return np.asarray(pil, dtype=np.uint8), counts


def _detect_lanes_hough(frame_rgb: np.ndarray) -> tuple[np.ndarray, int]:
    """기존 DetectRoadLane_01.py: Canny + 삼각 ROI 마스킹 + Probabilistic Hough Lines."""
    cv2 = get_cv2()
    vis = frame_rgb.copy()
    h, w = vis.shape[:2]
    if cv2 is not None:
        gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
        mask = np.zeros_like(edges)
        poly = np.array([[(int(w * 0.08), h), (int(w * 0.5), int(h * 0.52)), (int(w * 0.92), h)]], dtype=np.int32)
        cv2.fillPoly(mask, poly, 255)
        masked = cv2.bitwise_and(edges, mask)
        lines = cv2.HoughLinesP(masked, 2, np.pi / 180, 40, minLineLength=24, maxLineGap=15)
        count = 0 if lines is None else len(lines)
        if lines is not None:
            for ln in lines[:20]:
                x1, y1, x2, y2 = [int(v) for v in np.asarray(ln).reshape(-1)[:4]]
                cv2.line(vis, (x1, y1), (x2, y2), (255, 60, 40), 3)
        return vis, int(count)

    gray = frame_rgb.mean(axis=2).astype(np.float32)
    mag = np.hypot(sobel(gray, axis=1), sobel(gray, axis=0))
    yy, xx = np.mgrid[0:h, 0:w]
    roi = (yy >= int(h * 0.52)) & (xx >= int(w * 0.08)) & (xx <= int(w * 0.92))
    edge_pts = (mag > 45.0) & roi
    vis[edge_pts] = [255, 60, 40]
    return vis, int(max(1, edge_pts.sum() // 20))


def _detect_faces_haar(faces_rgb: np.ndarray, scale: float, min_n: int) -> tuple[np.ndarray, int, str]:
    """기존 DetectFaceswithCascadeClassifier.py."""
    cv2 = get_cv2()
    vis = faces_rgb.copy()
    xml_path = HAAR_DIR / "haarcascade_frontalface_default.xml"
    if cv2 is not None and hasattr(cv2, "CascadeClassifier") and xml_path.exists():
        cascade = cv2.CascadeClassifier(str(xml_path))
        if not cascade.empty():
            gray = cv2.cvtColor(faces_rgb, cv2.COLOR_RGB2GRAY)
            dets = cascade.detectMultiScale(gray, scaleFactor=scale, minNeighbors=min_n)
            for (x, y, w, h) in dets:
                cv2.rectangle(vis, (x, y), (x + w, y + h), (40, 140, 255), 3)
            return vis, int(len(dets)), "cv2_haar_cascade"

    r, g, b = faces_rgb[..., 0].astype(np.int16), faces_rgb[..., 1].astype(np.int16), faces_rgb[..., 2].astype(np.int16)
    skin = (r > 95) & (g > 40) & (b > 20) & (r > g) & (r > b) & ((r - g) > 15)
    labeled, n = label(skin)
    pil = Image.fromarray(vis)
    draw = ImageDraw.Draw(pil)
    count = 0
    for cid in range(1, n + 1):
        comp = labeled == cid
        if int(comp.sum()) > 1200:
            ys, xs = np.where(comp)
            draw.rectangle([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], outline=(40, 140, 255), width=3)
            count += 1
    return np.asarray(pil, dtype=np.uint8), max(1, count), "fallback_skin_blob"


def _camshift_track_red_target(frames_rgb: np.ndarray, iters: int) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """기존 camshift.py / ObjectTracking_inRange.py: HSV 색 마스크 기반 MeanShift/CamShift 단일 추적."""
    cv2 = get_cv2()
    centers: list[tuple[float, float]] = []
    # 초기 윈도우: 프레임 0의 빨강 객체 중심 주변
    f0 = frames_rgb[0]
    r0, g0, b0 = f0[..., 0].astype(np.int16), f0[..., 1].astype(np.int16), f0[..., 2].astype(np.int16)
    m0 = (r0 > 150) & (r0 - g0 > 70) & (r0 - b0 > 70)
    ys0, xs0 = np.where(m0)
    x, y = int(xs0.min()), int(ys0.min())
    w, h = max(8, int(xs0.max() - xs0.min() + 1)), max(8, int(ys0.max() - ys0.min() + 1))
    window = (x, y, w, h)

    if cv2 is not None:
        term = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, iters, 1)
        for frame in frames_rgb:
            hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
            prob = cv2.bitwise_or(
                cv2.inRange(hsv, np.array([0, 90, 90]), np.array([15, 255, 255])),
                cv2.inRange(hsv, np.array([165, 90, 90]), np.array([180, 255, 255])),
            )
            rot_rect, window = cv2.CamShift(prob, window, term)
            centers.append((round(float(rot_rect[0][0]), 2), round(float(rot_rect[0][1]), 2)))
    else:
        for frame in frames_rgb:
            r, g, b = frame[..., 0].astype(np.int16), frame[..., 1].astype(np.int16), frame[..., 2].astype(np.int16)
            mask = (r > 150) & (r - g > 70) & (r - b > 70)
            ys, xs = np.where(mask)
            if len(xs) > 0:
                centers.append((round(float(xs.mean()), 2), round(float(ys.mean()), 2)))

    last_vis = frames_rgb[-1].copy()
    pil = Image.fromarray(last_vis)
    draw = ImageDraw.Draw(pil)
    if len(centers) >= 2:
        draw.line(centers, fill=(255, 220, 40), width=2)
    return np.asarray(pil, dtype=np.uint8), centers


def run_expert(config: FoundationDetectionConfig | None = None) -> dict:
    cfg = config or FoundationDetectionConfig()
    seed_everything(cfg.seed)
    with measure_latency() as timer:
        shapes_rgb = load_sample_image("shapes.png")
        faces_rgb = load_sample_image("faces.jpg")
        sudoku_rgb = load_sample_image("sudoku.jpg")
        stream = inspect_video_stream("roadway_01.mp4", sample_count=1)
        lane_input = stream["frames_rgb"][0] if stream["backend"].startswith("opencv") else sudoku_rgb
        frames = load_conveyor_mot_frames()["frames"]

        shapes_vis, shape_counts = _classify_contours(shapes_rgb, cfg.min_shape_area)
        lane_vis, lane_segments = _detect_lanes_hough(lane_input)
        faces_vis, face_count, face_method = _detect_faces_haar(faces_rgb, cfg.haar_scale_factor, cfg.haar_min_neighbors)
        camshift_vis, trajectory = _camshift_track_red_target(frames, cfg.meanshift_iters)

        displacement = 0.0
        if len(trajectory) >= 2:
            displacement = float(np.hypot(trajectory[-1][0] - trajectory[0][0], trajectory[-1][1] - trajectory[0][1]))

        out_path = save_comparison_grid(
            [shapes_vis, lane_vis, faces_vis, camshift_vis],
            ["Contour Shapes", "Road Lane Hough", f"Haar Faces ({face_count})", "CamShift Track"],
            "ch01_detection_and_camshift_grid.png",
        )

    return {
        "mode": "expert",
        "backend": backend_name(),
        "shape_counts": shape_counts,
        "lane_segments": lane_segments,
        "face_count": face_count,
        "face_method": face_method,
        "camshift_points": len(trajectory),
        "camshift_displacement_px": round(displacement, 2),
        "saved_preview": str(out_path.relative_to(_REPO_ROOT)),
        "latency_ms": round(timer["elapsed_ms"], 3),
    }


if __name__ == "__main__":
    print_report("ch01 Expert", run_expert())

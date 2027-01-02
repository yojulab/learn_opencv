"""ch01 Beginner: Contour 도형 분류, Haar Cascade 얼굴 검출, HSV inRange 단일 객체 추적."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from scipy.ndimage import label

from shared.cv_backend import backend_name, get_cv2
from shared.env_config import print_report, seed_everything
from shared.lecture_data import HAAR_DIR, load_conveyor_mot_frames, load_sample_image


def _detect_shapes_basic(shapes_rgb: np.ndarray) -> int:
    cv2 = get_cv2()
    if cv2 is not None:
        gray = cv2.cvtColor(shapes_rgb, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        return sum(1 for c in contours if cv2.contourArea(c) > 300)
    gray = shapes_rgb.mean(axis=2)
    mask = gray < 235.0
    labeled, n = label(mask)
    return sum(1 for cid in range(1, n + 1) if int((labeled == cid).sum()) > 300)


def _detect_faces_basic(faces_rgb: np.ndarray) -> tuple[int, str]:
    cv2 = get_cv2()
    xml_path = HAAR_DIR / "haarcascade_frontalface_default.xml"
    if cv2 is not None and hasattr(cv2, "CascadeClassifier") and xml_path.exists():
        cascade = cv2.CascadeClassifier(str(xml_path))
        if not cascade.empty():
            gray = cv2.cvtColor(faces_rgb, cv2.COLOR_RGB2GRAY)
            dets = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4)
            return int(len(dets)), "cv2_haar_cascade"
    # Fallback skin-region connected components when cv2 is unavailable
    r, g, b = faces_rgb[..., 0].astype(np.int16), faces_rgb[..., 1].astype(np.int16), faces_rgb[..., 2].astype(np.int16)
    skin = (r > 95) & (g > 40) & (b > 20) & (r > g) & (r > b) & ((r - g) > 15)
    labeled, n = label(skin)
    count = sum(1 for cid in range(1, n + 1) if int((labeled == cid).sum()) > 1200)
    return max(1, count), "fallback_skin_blob"


def _track_red_object_hsv(frames_rgb: np.ndarray) -> int:
    """기존 ObjectTracking_inRange.py: 빨강 타깃의 프레임별 무게중심 추적."""
    cv2 = get_cv2()
    tracked = 0
    for frame in frames_rgb:
        if cv2 is not None:
            hsv = cv2.cvtColor(frame, cv2.COLOR_RGB2HSV)
            m1 = cv2.inRange(hsv, np.array([0, 90, 90]), np.array([15, 255, 255]))
            m2 = cv2.inRange(hsv, np.array([165, 90, 90]), np.array([180, 255, 255]))
            mask = cv2.bitwise_or(m1, m2)
        else:
            r, g, b = frame[..., 0].astype(np.int16), frame[..., 1].astype(np.int16), frame[..., 2].astype(np.int16)
            mask = ((r > 150) & (r - g > 70) & (r - b > 70)).astype(np.uint8) * 255
        if int((mask > 0).sum()) >= 20:
            tracked += 1
    return tracked


def run_beginner() -> dict:
    seed_everything(42)
    shapes_rgb = load_sample_image("shapes.png")
    faces_rgb = load_sample_image("faces.jpg")
    frames = load_conveyor_mot_frames()["frames"]

    shape_count = _detect_shapes_basic(shapes_rgb)
    face_count, face_method = _detect_faces_basic(faces_rgb)
    hsv_tracked_frames = _track_red_object_hsv(frames)

    return {
        "mode": "beginner",
        "backend": backend_name(),
        "source_assets": [
            "data/images/shapes.png",
            "data/images/faces.jpg",
            "data/haar_cascades/haarcascade_frontalface_default.xml",
            "data/sequences/conveyor_mot_frames.npz",
        ],
        "detected_shapes": int(shape_count),
        "detected_faces": int(face_count),
        "face_method": face_method,
        "hsv_tracked_frames": int(hsv_tracked_frames),
        "total_frames": int(len(frames)),
    }


if __name__ == "__main__":
    print_report("ch01 Beginner", run_beginner())

"""step03: Haar Cascade 얼굴 검출 (OpenCV 5.1.0 및 무설치 환경 피부색 연결 컴포넌트 폴백 포함).

[학습 목표]
- 사전 학습된 `haarcascade_frontalface_default.xml`을 로드하여 `faces.jpg`에서 다중 얼굴 영역을 검출합니다.
- OpenCV 5.1.0 등 `CascadeClassifier`가 제거/비활성화된 환경에서도 안전하게 동작하도록 `hasattr(cv2, "CascadeClassifier")` 가드를 적용합니다.
- 폴백 경로에서는 RGB 피부색 휴리스틱($R > 95, G > 40, B > 20, R > G, R > B, R - G > 15$)과 연결 컴포넌트 라벨링으로 얼굴 후보를 검출합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 `_detect_faces_basic`과 `02_expert.py`의 `_detect_faces_haar`를 단일 기능 스크립트로 정리했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import label

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import HAAR_DIR, load_sample_image


def run_step(scale_factor: float = 1.1, min_neighbors: int = 4) -> dict:
    """faces.jpg에서 Haar Cascade(또는 피부색 연결 컴포넌트 폴백)로 얼굴 바운딩 박스를 검출합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_step03_face_detection_haar") as timer:
        # [1단계] 얼굴 이미지(faces.jpg) 및 Haar Cascade XML 경로 확인
        faces_rgb = load_sample_image("faces.jpg")
        xml_path = HAAR_DIR / "haarcascade_frontalface_default.xml"
        boxes: list[list[int]] = []
        method = "fallback_skin_blob"

        # [2단계] OpenCV 4.x CascadeClassifier 가드 검사 및 다중 스케일 얼굴 검출
        if cv2 is not None and hasattr(cv2, "CascadeClassifier") and xml_path.exists():
            cascade = cv2.CascadeClassifier(str(xml_path))
            if not cascade.empty():
                gray = cv2.cvtColor(faces_rgb, cv2.COLOR_RGB2GRAY)
                dets = cascade.detectMultiScale(gray, scaleFactor=scale_factor, minNeighbors=min_neighbors)
                boxes = [[int(x), int(y), int(w), int(h)] for (x, y, w, h) in dets]
                method = "cv2_haar_cascade"

        # [3단계] OpenCV 5.1.0 또는 cv2 미설치 환경: RGB 피부색 영역 연결 컴포넌트 폴백
        if method != "cv2_haar_cascade":
            r = faces_rgb[..., 0].astype(np.int16)
            g = faces_rgb[..., 1].astype(np.int16)
            b = faces_rgb[..., 2].astype(np.int16)
            skin_mask = (r > 95) & (g > 40) & (b > 20) & (r > g) & (r > b) & ((r - g) > 15)
            labeled, num_comp = label(skin_mask)
            for cid in range(1, num_comp + 1):
                comp = labeled == cid
                if int(comp.sum()) > 1200:
                    ys, xs = np.where(comp)
                    x, y = int(xs.min()), int(ys.min())
                    w, h = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
                    boxes.append([x, y, w, h])
            if not boxes:
                boxes.append([0, 0, 1, 1])

        areas = [w * h for (_, _, w, h) in boxes]
        mean_box_area = float(np.mean(areas)) if areas else 0.0

        # [4단계] 검출된 얼굴 바운딩박스 오버레이 및 박스 면적 분포 시각화 저장
        pil_face = Image.fromarray(faces_rgb.copy())
        draw = ImageDraw.Draw(pil_face)
        for idx, (bx, by, bw, bh) in enumerate(boxes):
            draw.rectangle([bx, by, bx + bw, by + bh], outline=(45, 225, 110), width=2)
            draw.text((bx + 2, max(0, by - 12)), f"F{idx + 1}", fill=(45, 225, 110))

        out_path = plot_and_show_panels(
            [
                {"title": "Input Image", "image": faces_rgb},
                {"title": f"Detected Faces ({method})", "image": np.asarray(pil_face, dtype=np.uint8)},
                {
                    "title": "Face Box Areas (px)",
                    "y": [float(a) for a in areas[:8]] if areas else [0.0],
                    "x": [f"F{i + 1}" for i in range(len(areas[:8]))] if areas else ["none"],
                    "kind": "bar",
                },
            ],
            "ch04_step03_face_haar.png",
            suptitle="Ch04 Step03: Face Detection (Haar / Fallback)",
        )

    return {
        "step": "step03",
        "feature": "face_detection_haar",
        "backend": backend_name(),
        "method": method,
        "xml_exists": xml_path.exists(),
        "image_shape": [int(v) for v in faces_rgb.shape],
        "detected_faces": len(boxes),
        "mean_box_area_px": round(mean_box_area, 1),
        "sample_boxes_xywh": boxes[:5],
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step03: Haar Face Detection", run_step())

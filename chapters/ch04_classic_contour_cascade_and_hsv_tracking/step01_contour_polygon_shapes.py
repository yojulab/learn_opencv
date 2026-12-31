"""step01: 윤곽선(Contour) 추출 및 다각형 근사(approxPolyDP) / 원형도 기반 도형 자동 분류.

[학습 목표]
- `shapes.png`에서 Gaussian Blur + Canny 에지로 경계선을 추출하고 `findContours`로 닫힌 외곽선을 찾습니다.
- 둘레($P = \\mathrm{arcLength}$)에 비례하는 허용 오차($\\epsilon = 0.03 P$)로 `approxPolyDP` 다각형 근사를 수행해 꼭짓점 수로 삼각형(3)·사각형(4)·원(>4)을 분류합니다.
- OpenCV 미설치 환경에서는 연결 컴포넌트(`scipy.ndimage.label`)의 원형도($C = \\frac{4\\pi A}{P^2}$)와 바운딩 박스 채움 비율(fill ratio)로 동일하게 분류합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 `_detect_shapes_basic`과 `02_expert.py`의 `_classify_contours` 도형 분류 로직을 독립 실행 가능한 스텝으로 분리했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion, label

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def run_step(min_area: int = 350) -> dict:
    """shapes.png에서 외곽선을 추출해 삼각형·사각형·원을 자동 분류하고 정량 통계를 반환합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_step01_contour_polygon_shapes") as timer:
        # [1단계] 도형 실습 이미지(shapes.png) 로드
        shapes_rgb = load_sample_image("shapes.png")
        counts = {"triangle": 0, "rectangle": 0, "circle": 0, "other": 0}
        details: list[dict] = []

        if cv2 is not None:
            # [2단계-CV2] 그레이스케일 -> 가우시안 블러 -> Canny 에지 -> 외곽선(RETR_EXTERNAL) 추출
            gray = cv2.cvtColor(shapes_rgb, cv2.COLOR_RGB2GRAY)
            edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
            edge_or_mask_vis = edges
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            # [3단계-CV2] 면적 필터링 후 arcLength 기반 approxPolyDP 꼭짓점 수 및 원형도로 도형 판별
            for idx, contour in enumerate(contours):
                area = float(cv2.contourArea(contour))
                if area < min_area:
                    continue
                peri = float(cv2.arcLength(contour, True))
                approx = cv2.approxPolyDP(contour, 0.03 * peri, True)
                vertices = int(len(approx))
                circularity = (4.0 * np.pi * area / (peri * peri)) if peri > 0 else 0.0

                if vertices == 3:
                    shape_name = "triangle"
                elif vertices == 4:
                    shape_name = "rectangle"
                elif vertices > 4:
                    shape_name = "circle"
                else:
                    shape_name = "other"

                counts[shape_name] += 1
                x, y, w, h = cv2.boundingRect(approx)
                details.append(
                    {
                        "id": idx,
                        "shape": shape_name,
                        "vertices": vertices,
                        "area": round(area, 1),
                        "circularity": round(float(circularity), 3),
                        "bbox": [int(x), int(y), int(w), int(h)],
                    }
                )
        else:
            # [2단계-폴백] 밝기 임계값 연결 컴포넌트 라벨링
            gray = shapes_rgb.mean(axis=2)
            mask = gray < 235.0
            edge_or_mask_vis = (mask.astype(np.uint8)) * 255
            labeled, num_comp = label(mask)

            # [3단계-폴백] 경계 픽셀 기반 원형도(4πA/P²)와 사각 채움 비율(area / bbox_area)로 분류
            for cid in range(1, num_comp + 1):
                comp = labeled == cid
                area = int(comp.sum())
                if area < min_area:
                    continue
                ys, xs = np.where(comp)
                boundary = comp & ~binary_erosion(comp, np.ones((3, 3)))
                perim = max(float(boundary.sum()), 1.0)
                circularity = 4.0 * np.pi * area / (perim * perim)
                bw = int(xs.max() - xs.min() + 1)
                bh = int(ys.max() - ys.min() + 1)
                fill_ratio = area / max(float(bw * bh), 1.0)

                if circularity > 0.78:
                    shape_name = "circle"
                elif fill_ratio > 0.78:
                    shape_name = "rectangle"
                else:
                    shape_name = "triangle"

                counts[shape_name] += 1
                details.append(
                    {
                        "id": cid,
                        "shape": shape_name,
                        "vertices": None,
                        "area": float(area),
                        "circularity": round(float(circularity), 3),
                        "bbox": [int(xs.min()), int(ys.min()), bw, bh],
                    }
                )

        # [4단계] 분류된 바운딩박스·라벨 오버레이 및 도형 개수 막대 그래프 시각화
        pil_ann = Image.fromarray(shapes_rgb.copy())
        draw = ImageDraw.Draw(pil_ann)
        color_map = {
            "triangle": (235, 75, 65),
            "rectangle": (40, 200, 110),
            "circle": (55, 130, 245),
            "other": (220, 180, 40),
        }
        for item in details:
            bx, by, bw, bh = item["bbox"]
            col = color_map.get(item["shape"], (220, 220, 220))
            draw.rectangle([bx, by, bx + bw, by + bh], outline=col, width=2)
            draw.text((bx + 2, max(0, by - 12)), item["shape"][:4], fill=col)

        out_path = plot_and_show_panels(
            [
                {"title": "Input Shapes", "image": shapes_rgb},
                {"title": "Edge / Binary Mask", "image": edge_or_mask_vis},
                {"title": "Classified Shapes", "image": np.asarray(pil_ann, dtype=np.uint8)},
                {
                    "title": "Shape Counts",
                    "y": [counts["triangle"], counts["rectangle"], counts["circle"], counts["other"]],
                    "x": ["tri", "rect", "circ", "other"],
                    "kind": "bar",
                },
            ],
            "ch04_step01_contour_shapes.png",
            suptitle="Ch04 Step01: Contour & Polygon Shape Classification",
        )

    return {
        "step": "step01",
        "feature": "contour_polygon_shapes",
        "backend": backend_name(),
        "image_shape": [int(v) for v in shapes_rgb.shape],
        "min_area_threshold": int(min_area),
        "total_classified": int(sum(counts.values())),
        "shape_counts": counts,
        "sample_shapes": details[:8],
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step01: Contour Polygon Shapes", run_step())

"""L2_01. 윤곽선 기반 부품 자동 ROI 추출 및 JSON 좌표 저장 파이프라인.

부품 내 마커/구성 요소를 윤곽선으로 자동 검출해 개별 ROI 이미지로 크롭하고,
좌표·면적·중심점 메타데이터를 JSON으로 기록합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.viewer import show_image


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="부품 자동 윤곽선 ROI 크롭 파이프라인")
    parser.add_argument("--min-area", type=float, default=1200.0, help="최소 ROI 면적(px)")
    parser.add_argument("--max-area", type=float, default=12000.0, help="최대 ROI 면적(px)")
    parser.add_argument("--pad", type=int, default=6, help="크롭 여유 픽셀")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    return parser.parse_known_args()[0]


def main() -> None:
    args = parse_args()
    samples_dir = ensure_samples()
    img = cv2.imread(str(samples_dir / "reference_clean_part.png"))
    if img is None:
        raise FileNotFoundError("reference_clean_part.png 로드 실패")

    h_img, w_img = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # HSV 채도(S) 마스크 + Canny 에지 결합으로 컬러 마커와 무채색 부품 윤곽을 함께 포착합니다.
    sat = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[:, :, 1]
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 40, 120)
    combined = cv2.bitwise_or(cv2.threshold(sat, 80, 255, cv2.THRESH_BINARY)[1], edges)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out_dir = get_output_dir("ch05")
    roi_dir = out_dir / "rois"
    roi_dir.mkdir(parents=True, exist_ok=True)

    overlay = img.copy()
    records: list[dict[str, Any]] = []
    idx = 0
    # 상->하, 좌->우 순서로 정렬해 ROI 번호가 매 실행마다 일관되도록 합니다.
    for cnt in sorted(contours, key=lambda c: (cv2.boundingRect(c)[1], cv2.boundingRect(c)[0])):
        area = float(cv2.contourArea(cnt))
        if not (args.min_area <= area <= args.max_area):
            continue
        idx += 1
        x, y, w, h = cv2.boundingRect(cnt)
        # 패딩 적용 시 이미지 경계(0~w_img, 0~h_img)를 벗어나지 않도록 클램핑합니다.
        x0 = max(0, x - args.pad)
        y0 = max(0, y - args.pad)
        x1 = min(w_img, x + w + args.pad)
        y1 = min(h_img, y + h + args.pad)
        crop = img[y0:y1, x0:x1]
        crop_path = roi_dir / f"roi_{idx:02d}.png"
        cv2.imwrite(str(crop_path), crop)

        # 이미지 모멘트(m10/m00, m01/m00)로 윤곽선 무게중심 좌표를 계산합니다.
        moments = cv2.moments(cnt)
        cx = (
            round(moments["m10"] / moments["m00"], 1)
            if moments["m00"] > 0
            else round(x + w / 2, 1)
        )
        cy = (
            round(moments["m01"] / moments["m00"], 1)
            if moments["m00"] > 0
            else round(y + h / 2, 1)
        )
        records.append(
            {
                "id": idx,
                "bbox_xywh": [int(x0), int(y0), int(x1 - x0), int(y1 - y0)],
                "area_px": round(area, 1),
                "centroid_xy": [cx, cy],
                "crop_path": str(crop_path),
            }
        )
        cv2.rectangle(overlay, (x0, y0), (x1, y1), (40, 220, 90), 2)
        overlay = draw_korean_text(
            overlay,
            f"ROI #{idx}",
            pos=(x0, max(4, y0 - 22)),
            font_size=14,
            color_bgr=(40, 220, 90),
        )

    overview_path = show_image(
        "L2_01_part_contour_roi_pipeline",
        overlay,
        save_path=out_dir / "l2_01_roi_overview.png",
        view_mode=args.view_mode,
    )
    # JSON 요약: 검출 ROI 개수, 전체 오버뷰 경로, ROI별 박스·면적·무게중심·크롭 경로
    payload = {
        "input": "reference_clean_part.png",
        "roi_count": len(records),
        "overview_path": str(overview_path),
        "rois": records,
    }
    json_path = out_dir / "l2_01_rois.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

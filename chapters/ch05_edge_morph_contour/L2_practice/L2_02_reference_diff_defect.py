"""L2_02. 기준 영상 차영상(`absdiff`) 기반 외관 결함 탐지기.

정상 기준 영상(reference_clean_part.png)과 검사 영상(defective_part.png)의
절대 차영상을 구하고 모폴로지 정제 후 결함 바운딩 박스와 JSON 리포트를 출력합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text, make_grid_2x2
from shared.viewer import show_image


def detect_defects_absdiff(
    ref_bgr: np.ndarray,
    test_bgr: np.ndarray,
    diff_thresh: int = 30,
    min_area: float = 120.0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[dict[str, Any]]]:
    """두 정렬된 영상의 차영상으로 결함 영역과 박스 목록을 추출합니다."""
    # 미세 정렬 오차나 센서 노이즈로 인한 오탐을 줄이기 위해 가우시안 블러 후 비교합니다.
    ref_gray = cv2.GaussianBlur(cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    test_gray = cv2.GaussianBlur(cv2.cvtColor(test_bgr, cv2.COLOR_BGR2GRAY), (5, 5), 0)

    # uint8 단순 뺄셈(음수 래핑) 대신 항상 |ref - test| 절댓값을 반환하는 absdiff 사용
    diff = cv2.absdiff(ref_gray, test_gray)
    _, mask = cv2.threshold(diff, diff_thresh, 255, cv2.THRESH_BINARY)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    overlay = test_bgr.copy()
    defects: list[dict[str, Any]] = []
    for cnt in sorted(contours, key=cv2.contourArea, reverse=True):
        area = float(cv2.contourArea(cnt))
        if area < min_area:
            continue
        x, y, w, h = cv2.boundingRect(cnt)
        defects.append(
            {
                "id": len(defects) + 1,
                "bbox_xywh": [int(x), int(y), int(w), int(h)],
                "area_px": round(area, 1),
            }
        )
        cv2.rectangle(overlay, (x, y), (x + w, y + h), (35, 35, 240), 3)
        overlay = draw_korean_text(
            overlay,
            f"D{len(defects)} ({int(area)}px)",
            pos=(x, max(4, y - 24)),
            font_size=14,
            color_bgr=(35, 35, 240),
        )
    return diff, mask, overlay, defects


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="absdiff 기반 외관 결함 탐지기")
    parser.add_argument("--diff-thresh", type=int, default=30, help="차영상 이진화 임계값")
    parser.add_argument("--min-area", type=float, default=120.0, help="최소 결함 면적(px)")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    return parser.parse_known_args()[0]


def main() -> None:
    args = parse_args()
    samples_dir = ensure_samples()
    ref_img = cv2.imread(str(samples_dir / "reference_clean_part.png"))
    test_img = cv2.imread(str(samples_dir / "defective_part.png"))
    if ref_img is None or test_img is None:
        raise FileNotFoundError("reference_clean_part.png 또는 defective_part.png 로드 실패")

    diff, mask, overlay, defects = detect_defects_absdiff(
        ref_img,
        test_img,
        diff_thresh=args.diff_thresh,
        min_area=args.min_area,
    )
    # 작은 밝기 차이도 잘 보이도록 2.5배 증폭 후 INFERNO 컬러맵으로 히트맵화합니다.
    diff_scaled = np.clip(diff.astype(np.float32) * 2.5, 0, 255).astype(np.uint8)
    diff_heat = cv2.applyColorMap(diff_scaled, cv2.COLORMAP_INFERNO)

    grid = make_grid_2x2(
        [ref_img, test_img, diff_heat, overlay],
        titles=[
            "1. 정상 기준 (reference)",
            "2. 검사 대상 (defective)",
            f"3. absdiff 히트맵 (T={args.diff_thresh})",
            f"4. 검출 결함 ({len(defects)}건)",
        ],
    )
    out_dir = get_output_dir("ch05")
    grid_path = show_image(
        "L2_02_reference_diff_defect",
        grid,
        save_path=out_dir / "l2_02_defect_grid.png",
        view_mode=args.view_mode,
    )
    # JSON 리포트: 최종 판정(NG/OK), 결함 건수, 총 결함 면적(px), 개별 결함 박스 목록
    report = {
        "reference": "reference_clean_part.png",
        "target": "defective_part.png",
        "diff_thresh": args.diff_thresh,
        "min_area": args.min_area,
        "verdict": "NG" if defects else "OK",
        "defect_count": len(defects),
        "total_defect_area_px": round(sum(d["area_px"] for d in defects), 1),
        "defects": defects,
        "grid_path": str(grid_path),
    }
    json_path = out_dir / "l2_02_defects.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

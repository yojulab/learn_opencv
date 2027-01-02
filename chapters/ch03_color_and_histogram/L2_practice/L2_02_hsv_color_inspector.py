"""L2_02. 강건 HSV 컬러 검사기 (2x2 패널 + JSON 리포트).

Red 0/180도 양단 래핑과 모폴로지 미세 노이즈 제거를 결합해
부품 위 4색 마커의 존재 여부와 픽셀 면적·바운딩 박스를 판정합니다.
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

# 4색 마커 시각화 색상(BGR) 및 OpenCV uint8 HSV 검출 범위 (H: 0~179, S/V: 0~255)
DEFAULT_HSV_SPECS: dict[str, dict[str, Any]] = {
    "red": {
        "bgr": (40, 40, 235),
        "ranges": [((0, 90, 50), (10, 255, 255)), ((170, 90, 50), (179, 255, 255))],
    },
    "green": {
        "bgr": (45, 200, 60),
        "ranges": [((38, 90, 50), (85, 255, 255))],
    },
    "blue": {
        "bgr": (230, 110, 40),
        "ranges": [((95, 90, 50), (132, 255, 255))],
    },
    "yellow": {
        "bgr": (30, 220, 235),
        "ranges": [((18, 90, 50), (36, 255, 255))],
    },
}


def build_color_mask(
    hsv: np.ndarray,
    ranges: list[tuple[tuple[int, int, int], tuple[int, int, int]]],
) -> np.ndarray:
    """단일 또는 분할 HSV 범위로 마스크를 생성하고 소형 노이즈를 제거합니다."""
    mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    for lo, hi in ranges:
        mask = cv2.bitwise_or(
            mask,
            cv2.inRange(hsv, np.array(lo, dtype=np.uint8), np.array(hi, dtype=np.uint8)),
        )
    # 타원형 5x5 커널: OPEN으로 배경 잡점을 제거하고 CLOSE로 마커 내부 구멍을 메웁니다.
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    return mask


def inspect_colors(
    img_bgr: np.ndarray,
    min_area: int = 500,
    target_color: str = "all",
) -> tuple[np.ndarray, list[np.ndarray], list[dict[str, Any]]]:
    """4색 마커를 검출하고 오버레이 이미지·개별 마스크 시각화·리포트를 반환합니다."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    overlay = img_bgr.copy()
    mask_panels: list[np.ndarray] = []
    findings: list[dict[str, Any]] = []

    names = list(DEFAULT_HSV_SPECS.keys()) if target_color == "all" else [target_color]
    for name in names:
        spec = DEFAULT_HSV_SPECS[name]
        mask = build_color_mask(hsv, spec["ranges"])
        # RETR_EXTERNAL: 외곽 윤곽선만 추출해 내부 구멍 컨투어의 중복 집계를 피합니다.
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        valid_boxes: list[list[int]] = []
        total_area = 0.0
        for cnt in contours:
            area = float(cv2.contourArea(cnt))
            if area < min_area:
                continue
            x, y, w, h = cv2.boundingRect(cnt)
            total_area += area
            valid_boxes.append([int(x), int(y), int(w), int(h)])
            cv2.rectangle(overlay, (x, y), (x + w, y + h), spec["bgr"], 2)
            overlay = draw_korean_text(
                overlay,
                f"{name} ({int(area)}px)",
                pos=(x, max(4, y - 24)),
                font_size=14,
                color_bgr=spec["bgr"],
            )
        status = "PASS" if valid_boxes else "MISSING"
        findings.append(
            {
                "color": name,
                "status": status,
                "count": len(valid_boxes),
                "total_area_px": round(total_area, 1),
                "boxes_xywh": valid_boxes,
            }
        )
        masked = cv2.bitwise_and(img_bgr, img_bgr, mask=mask)
        mask_panels.append(masked)

    return overlay, mask_panels, findings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="강건 HSV 컬러 마커 검사기")
    parser.add_argument("--source", choices=["clean", "lowlight"], default="lowlight")
    parser.add_argument(
        "--target",
        choices=["all", "red", "green", "blue", "yellow"],
        default="all",
    )
    parser.add_argument("--min-area", type=int, default=500, help="최소 검출 면적(px)")
    parser.add_argument(
        "--apply-clahe",
        action="store_true",
        help="검사 전 LAB L-채널 CLAHE 적용",
    )
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    return parser.parse_known_args()[0]


def main() -> None:
    args = parse_args()
    samples_dir = ensure_samples()
    fname = "reference_clean_part.png" if args.source == "clean" else "lowlight_backlit_part.png"
    img = cv2.imread(str(samples_dir / fname))
    if img is None:
        raise FileNotFoundError(f"이미지를 찾을 수 없습니다: {fname}")

    if args.apply_clahe:
        # 저조도 영상의 색상 검출률을 높이기 위해 밝기(L) 채널만 CLAHE로 보정합니다.
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
        img = cv2.cvtColor(cv2.merge([clahe.apply(l_ch), a_ch, b_ch]), cv2.COLOR_LAB2BGR)

    overlay, mask_panels, findings = inspect_colors(
        img,
        min_area=args.min_area,
        target_color=args.target,
    )
    union_mask_view = mask_panels[0] if len(mask_panels) == 1 else np.maximum.reduce(mask_panels)
    hsv_vis = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    s_vis = cv2.applyColorMap(hsv_vis[:, :, 1], cv2.COLORMAP_VIRIDIS)

    grid = make_grid_2x2(
        [img, s_vis, union_mask_view, overlay],
        titles=[
            f"입력 ({args.source}{'+CLAHE' if args.apply_clahe else ''})",
            "HSV S(채도) 맵",
            f"검출 마스크 합집합 ({args.target})",
            "최종 검출 오버레이",
        ],
    )
    out_dir = get_output_dir("ch03")
    out_path = show_image(
        "L2_02_hsv_color_inspector",
        grid,
        save_path=out_dir / "l2_02_hsv_inspector_grid.png",
        view_mode=args.view_mode,
    )
    # JSON 리포트: 색상별 PASS/MISSING 상태, 검출 개수, 면적(px), 바운딩 박스(xywh)
    report = {
        "source": fname,
        "apply_clahe": args.apply_clahe,
        "target": args.target,
        "min_area": args.min_area,
        "findings": findings,
        "grid_path": str(out_path),
    }
    report_path = out_dir / "l2_02_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

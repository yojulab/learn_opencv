"""L2_02. 불균일 조명 영상 이진화 파이프라인.

lowlight_backlit_part.png에 대해 노이즈 제거(Bilateral/Gaussian) →
적응형 이진화(ADAPTIVE_THRESH_GAUSSIAN_C) 단계를 거쳐 2x2 비교 그리드와 통계를 저장합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="불균일 조명 노이즈 제거 + 적응형 이진화")
    parser.add_argument("--block-size", type=int, default=25, help="적응형 이진화 블록 크기(홀수)")
    parser.add_argument("--c", type=int, default=5, help="국소 임계 보정 상수 C")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    return parser.parse_known_args()[0]


def main() -> None:
    args = parse_args()
    # adaptiveThreshold() 요구사항: block_size는 3 이상의 홀수
    block_size = (
        args.block_size
        if args.block_size % 2 == 1 and args.block_size >= 3
        else args.block_size + 1
    )

    samples_dir = ensure_samples()
    img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"))
    if img is None:
        raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # 경계선은 보존하면서 표면 노이즈만 억제하기 위해 Bilateral 필터를 먼저 적용합니다.
    denoised = cv2.bilateralFilter(gray, d=7, sigmaColor=45, sigmaSpace=45)
    otsu_t, otsu_bin = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adapt_bin = cv2.adaptiveThreshold(
        denoised,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        block_size,
        args.c,
    )
    # 미세 점 노이즈 제거용 3x3 Open(침식 -> 팽창) 후처리
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    clean_bin = cv2.morphologyEx(adapt_bin, cv2.MORPH_OPEN, kernel)

    grid = make_grid_2x2(
        [img, denoised, otsu_bin, clean_bin],
        titles=[
            "1. 원본 (저조도·역광)",
            "2. Bilateral 디노이즈",
            f"3. 비교용 Otsu (T={otsu_t:.1f})",
            f"4. Adaptive+Open (b={block_size}, C={args.c})",
        ],
    )
    out_dir = get_output_dir("ch04")
    grid_path = show_image(
        "L2_02_uneven_light_binarizer",
        grid,
        save_path=out_dir / "l2_02_uneven_light_grid.png",
        view_mode=args.view_mode,
    )
    # 통계 JSON: Otsu 자동 임계값과 두 이진화 방식의 전경(흰색 픽셀) 비율(%)
    stats = {
        "input": "lowlight_backlit_part.png",
        "block_size": block_size,
        "c": args.c,
        "otsu_threshold": round(float(otsu_t), 2),
        "otsu_foreground_pct": round(float(np.mean(otsu_bin > 0) * 100.0), 2),
        "adaptive_clean_foreground_pct": round(float(np.mean(clean_bin > 0) * 100.0), 2),
        "grid_path": str(grid_path),
    }
    stats_path = out_dir / "l2_02_stats.json"
    stats_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

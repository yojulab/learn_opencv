# %% [markdown]
# # L1_05. HSV `cv2.inRange` 다중 색상 마스킹 스윕
# Red(0°/180° 양단 래핑), Green, Blue, Yellow 4색 마커를 HSV 범위로 검출합니다.
# (Head 환경에서는 트랙바로 실시간 임계값 튜닝을 확장할 수 있으며, 기본 실행은 비블로킹으로 저장합니다.)

# %%
from __future__ import annotations

import argparse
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
from shared.viewer import resolve_view_mode, show_image

# %%
parser = argparse.ArgumentParser(description="HSV inRange 다중 색상 마스킹")
parser.add_argument("--min-sat", type=int, default=90, help="최소 채도(S) 임계값")
parser.add_argument("--min-val", type=int, default=60, help="최소 명도(V) 임계값")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "reference_clean_part.png"))
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")
# 조명 밝기 변화에 덜 민감한 색상 분리를 위해 BGR -> HSV 변환
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

# OpenCV의 H 채널은 0~179 원형 각도이므로 빨강(Red)은 양 끝(0~10, 170~179) 두 구간을 합칩니다.
color_ranges: dict[str, list[tuple[tuple[int, int, int], tuple[int, int, int]]]] = {
    "red": [
        ((0, args.min_sat, args.min_val), (10, 255, 255)),
        ((170, args.min_sat, args.min_val), (179, 255, 255)),
    ],
    "green": [((38, args.min_sat, args.min_val), (85, 255, 255))],
    "blue": [((95, args.min_sat, args.min_val), (132, 255, 255))],
    "yellow": [((18, args.min_sat, args.min_val), (36, 255, 255))],
}

# %%
masked_tiles: list[np.ndarray] = []
titles: list[str] = []
for name, ranges in color_ranges.items():
    # 단일 채널 이진 마스크 (H, W) uint8: 범위 안은 255, 밖은 0
    mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
    for lo, hi in ranges:
        sub_mask = cv2.inRange(
            hsv,
            np.array(lo, dtype=np.uint8),
            np.array(hi, dtype=np.uint8),
        )
        mask = cv2.bitwise_or(mask, sub_mask)
    # mask가 255인 픽셀만 원본 BGR 색상을 남기고 나머지는 검정(0)으로 가립니다.
    masked = cv2.bitwise_and(img, img, mask=mask)
    px_count = int(np.count_nonzero(mask))
    ratio = px_count / float(mask.size) * 100.0
    print(f"[L1_05] {name:6s}: pixels={px_count:5d} ({ratio:.2f}%)")
    masked_tiles.append(masked)
    titles.append(f"{name.upper()} mask ({px_count} px)")

# %%
if resolve_view_mode(args.view_mode) == "head":
    # 대화형 Head 환경 안내: cv2.createTrackbar 기반 튜닝은 별도 콜백 모드로 확장 가능
    print("[L1_05] Head 모드 감지 — 비블로킹 show_image로 결과를 표시합니다.")

grid = make_grid_2x2(masked_tiles, titles=titles)
out_dir = get_output_dir("ch03")
out_path = show_image(
    "L1_05_hsv_inrange_masking",
    grid,
    save_path=out_dir / "l1_05_hsv_inrange_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

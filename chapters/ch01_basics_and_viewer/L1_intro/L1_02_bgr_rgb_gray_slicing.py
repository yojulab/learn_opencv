# %% [markdown]
# # L1_02. BGR↔RGB 변환, Grayscale, 채널 슬라이싱 & 병합
#
# OpenCV는 `BGR` 채널 순서를 사용하므로 Matplotlib/Pillow 연동 전 `RGB`로 변환해야 합니다.
# 이 실습에서는 단일 채널 추출(`cv2.split` / 슬라이싱)과 재병합(`cv2.merge`)을 2x2 그리드로 확인합니다.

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
from shared.grid_utils import bgr_to_rgb, make_grid_2x2
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="BGR/RGB/Gray 변환 및 채널 슬라이싱")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch01")
bgr = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if bgr is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
rgb = bgr_to_rgb(bgr)
gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

# 슬라이싱 기반 채널 분리 및 병합 (cv2.split보다 빠름)
ch_b, ch_g, ch_r = bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2]
merged_bgr = cv2.merge([ch_b, ch_g, ch_r])
assert np.array_equal(bgr, merged_bgr), "merge 결과가 원본과 다릅니다."

# 강조 시각화를 위해 B/R 채널을 단독 컬러 맵처럼 표현
zeros = np.zeros_like(ch_b)
red_only = cv2.merge([zeros, zeros, ch_r])
blue_only = cv2.merge([ch_b, zeros, zeros])

print(f"BGR shape={bgr.shape}, RGB shape={rgb.shape}, Gray shape={gray.shape}")
print(f"채널 평균(B, G, R) = ({ch_b.mean():.1f}, {ch_g.mean():.1f}, {ch_r.mean():.1f})")

# %%
grid = make_grid_2x2(
    [bgr, gray, red_only, blue_only],
    titles=["원본 BGR", "Grayscale (H, W)", "R 채널 슬라이스", "B 채널 슬라이스"],
    tile_size=(400, 300),
)
saved = show_image(
    "ch01_l1_02_bgr_rgb_gray_slicing",
    grid,
    save_path=out_dir / "L1_02_bgr_rgb_gray_slicing.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

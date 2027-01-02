# %% [markdown]
# # L1_05. 적응형 이진화 (`ADAPTIVE_THRESH_GAUSSIAN_C` vs `MEAN_C`)
# 불균일 조명·역광 영상에서 전역 Otsu가 무너지는 구간을 국소 적응 임계값으로 보완합니다.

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
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="Adaptive Thresholding 비교")
parser.add_argument("--block-size", type=int, default=25, help="국소 윈도우 홀수 크기")
parser.add_argument("--c", type=int, default=5, help="국소 평균에서 빼는 상수 C")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]
# adaptiveThreshold의 blockSize는 반드시 3 이상의 홀수여야 합니다.
block_size = (
    args.block_size
    if args.block_size % 2 == 1 and args.block_size >= 3
    else args.block_size + 1
)

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"))
if img is None:
    raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
denoised = cv2.GaussianBlur(gray, (5, 5), 0)

# 전역 Otsu(비교 기준) vs 국소 평균(MEAN_C) vs 가우시안 가중 평균(GAUSSIAN_C)
otsu_t, bin_otsu = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
bin_mean = cv2.adaptiveThreshold(
    denoised, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, block_size, args.c
)
bin_gauss = cv2.adaptiveThreshold(
    denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, block_size, args.c
)

# %%
print(f"[L1_05] block_size={block_size}, C={args.c}")
print(f"  Otsu(T={otsu_t:.1f}) 전경={np.mean(bin_otsu > 0) * 100:.1f}%")
print(f"  Adaptive Mean 전경={np.mean(bin_mean > 0) * 100:.1f}%")
print(f"  Adaptive Gaussian 전경={np.mean(bin_gauss > 0) * 100:.1f}%")

# %%
grid = make_grid_2x2(
    [gray, bin_otsu, bin_mean, bin_gauss],
    titles=[
        "원본 Grayscale (역광)",
        f"Global Otsu (T={otsu_t:.1f})",
        f"Adaptive MEAN (b={block_size}, C={args.c})",
        f"Adaptive GAUSSIAN (b={block_size}, C={args.c})",
    ],
)
out_dir = get_output_dir("ch04")
out_path = show_image(
    "L1_05_adaptive_threshold",
    grid,
    save_path=out_dir / "l1_05_adaptive_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

# %% [markdown]
# # L1_01. Sobel 기울기 및 Laplacian 2차 미분 에지
# `CV_32F` 정밀도로 Sobel X/Y, 기울기 크기(magnitude), Laplacian 2차 미분 결과를 비교합니다.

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
parser = argparse.ArgumentParser(description="Sobel X/Y 및 Laplacian 에지 계산")
parser.add_argument("--ksize", type=int, default=3, help="Sobel/Laplacian 커널 크기(홀수)")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]
ksize = args.ksize if args.ksize % 2 == 1 else args.ksize + 1

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "reference_clean_part.png"))
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")
# 에지 미분 연산은 밝기 변화율만 보므로 단일 채널 그레이스케일(H, W)로 변환합니다.
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 미분값은 음수(밝은→어두운 경계)를 포함하므로 uint8 대신 CV_32F로 계산해 손실을 막습니다.
sobel_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=ksize)
sobel_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=ksize)
magnitude = cv2.magnitude(sobel_x, sobel_y)
laplacian = cv2.Laplacian(gray, cv2.CV_32F, ksize=ksize)

# 시각화를 위해 절댓값을 취하고 [0, 255] uint8 범위로 변환합니다.
sx_u8 = cv2.convertScaleAbs(sobel_x)
sy_u8 = cv2.convertScaleAbs(sobel_y)
mag_u8 = np.clip(magnitude, 0, 255).astype(np.uint8)
lap_u8 = cv2.convertScaleAbs(laplacian)

# %%
print(f"[L1_01] ksize={ksize}")
print(f"  Sobel X max={sx_u8.max()}, Sobel Y max={sy_u8.max()}, "
      f"Mag mean={mag_u8.mean():.2f}, Laplacian mean={lap_u8.mean():.2f}")

# %%
grid = make_grid_2x2(
    [sx_u8, sy_u8, mag_u8, lap_u8],
    titles=[
        "Sobel X (수직 에지)",
        "Sobel Y (수평 에지)",
        "Gradient Magnitude",
        "Laplacian (2차 미분)",
    ],
)
out_dir = get_output_dir("ch05")
out_path = show_image(
    "L1_01_sobel_laplacian_grad",
    grid,
    save_path=out_dir / "l1_01_grad_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

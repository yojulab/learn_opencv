# %% [markdown]
# # L1_04. HSV / LAB 컬러 공간 변환 및 채널 분해
# BGR 이미지를 HSV(색상·채도·명도)와 LAB(명도·색차) 공간으로 변환해 각 채널 특성을 비교합니다.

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
parser = argparse.ArgumentParser(description="HSV/LAB 컬러 공간 변환 및 채널 분해")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "reference_clean_part.png"))
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# OpenCV uint8 HSV 범위: H=[0, 179](각도/2), S=[0, 255], V=[0, 255]
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
# OpenCV uint8 LAB 범위: L=[0, 255](밝기), A=[0, 255](녹-적), B=[0, 255](청-황)
lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)

h_ch, s_ch, v_ch = cv2.split(hsv)
l_ch, a_ch, b_ch = cv2.split(lab)

print(f"[L1_04] HSV 범위: H=[{h_ch.min()},{h_ch.max()}], S=[{s_ch.min()},{s_ch.max()}], "
      f"V=[{v_ch.min()},{v_ch.max()}]")
print(f"[L1_04] LAB 범위: L=[{l_ch.min()},{l_ch.max()}], A=[{a_ch.min()},{a_ch.max()}], "
      f"B=[{b_ch.min()},{b_ch.max()}]")

# %%
# H 채널은 0~179 범위이므로 시각화 전 0~255로 스케일링한 뒤 컬러맵을 적용합니다.
h_scaled = np.clip(h_ch.astype(np.float32) * (255.0 / 179.0), 0, 255).astype(np.uint8)
h_vis = cv2.applyColorMap(h_scaled, cv2.COLORMAP_HSV)
a_vis = cv2.applyColorMap(a_ch, cv2.COLORMAP_COOL)

grid = make_grid_2x2(
    [img, h_vis, s_ch, l_ch],
    titles=[
        "원본 BGR (reference_clean_part)",
        "HSV - H 채널 (색상, 0~179)",
        "HSV - S 채널 (채도)",
        "LAB - L 채널 (밝기 분리)",
    ],
)
out_dir = get_output_dir("ch03")
out_path = show_image(
    "L1_04_hsv_lab_conversion",
    grid,
    save_path=out_dir / "l1_04_hsv_lab_grid.png",
    view_mode=args.view_mode,
)

# LAB 채널 비교 패널도 추가 저장 (항상 headless 파일 저장)
lab_grid = make_grid_2x2(
    [l_ch, a_vis, b_ch, v_ch],
    titles=[
        "LAB - L (Luminance)",
        "LAB - A (Green-Red)",
        "LAB - B (Blue-Yellow)",
        "HSV - V (Value)",
    ],
)
lab_out = show_image(
    "L1_04_lab_channels",
    lab_grid,
    save_path=out_dir / "l1_04_lab_channels_grid.png",
    view_mode="headless",
)
print(f"저장 완료: {out_path}, {lab_out}")

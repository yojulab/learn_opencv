# %% [markdown]
# # L1_04. 고정 임계값 vs Otsu 자동 이진화
# 고정 임계값(80, 127)과 Otsu 자동 임계값(`cv2.THRESH_OTSU`)의 결과를 비교합니다.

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
parser = argparse.ArgumentParser(description="고정 임계값 vs Otsu 이진화 비교")
parser.add_argument("--thresh", type=int, default=127, help="고정 임계값")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"))
if img is None:
    raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")
# 이진화(cv2.threshold)는 단일 채널 (H, W) uint8 그레이스케일에서 수행합니다.
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
# Otsu는 히스토그램 쌍봉 분산을 이용하므로 가우시안 블러로 잡음을 줄여주면 안정적입니다.
blurred = cv2.GaussianBlur(gray, (5, 5), 0)

_, bin_low = cv2.threshold(gray, 80, 255, cv2.THRESH_BINARY)
_, bin_fixed = cv2.threshold(gray, args.thresh, 255, cv2.THRESH_BINARY)
# THRESH_OTSU 사용 시 thresh 인자(0)는 무시되고 자동 계산된 최적 임계값(otsu_t)이 반환됩니다.
otsu_t, bin_otsu = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

# %%
print(f"[L1_04] Fixed(80) 전경={np.mean(bin_low > 0) * 100:.1f}%, "
      f"Fixed({args.thresh}) 전경={np.mean(bin_fixed > 0) * 100:.1f}%, "
      f"Otsu(T={otsu_t:.1f}) 전경={np.mean(bin_otsu > 0) * 100:.1f}%")

# %%
grid = make_grid_2x2(
    [gray, bin_low, bin_fixed, bin_otsu],
    titles=[
        "원본 Grayscale",
        "고정 임계값 T=80",
        f"고정 임계값 T={args.thresh}",
        f"Otsu 자동 (T={otsu_t:.1f})",
    ],
)
out_dir = get_output_dir("ch04")
out_path = show_image(
    "L1_04_global_otsu_threshold",
    grid,
    save_path=out_dir / "l1_04_otsu_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

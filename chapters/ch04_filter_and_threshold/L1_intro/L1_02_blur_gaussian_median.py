# %% [markdown]
# # L1_02. Box / Gaussian / Median 필터 비교
# 혼합 노이즈(`noisy_part.png`)에 3가지 대표 공간 필터를 적용해 PSNR과 시각적 복원 품질을 비교합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="Box, Gaussian, Median 블러 비교")
parser.add_argument("--ksize", type=int, default=5, help="홀수 커널 크기")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]
# Gaussian/Median 커널은 중심 픽셀이 명확해야 하므로 짝수 입력 시 홀수로 보정합니다.
ksize = args.ksize if args.ksize % 2 == 1 else args.ksize + 1

# %%
samples_dir = ensure_samples()
clean = cv2.imread(str(samples_dir / "reference_clean_part.png"))
noisy = cv2.imread(str(samples_dir / "noisy_part.png"))
if clean is None or noisy is None:
    raise FileNotFoundError("필수 샘플 이미지를 불러오지 못했습니다.")

# - Box(blur): 동일 가중치 평균 (빠르지만 엣지 흐림)
# - GaussianBlur(sigmaX=0): 커널 크기에서 표준편차를 자동 계산해 부드럽게 평균
# - medianBlur: 중앙값 사용으로 소금-후추(임펄스) 노이즈 제거에 탁월
box_img = cv2.blur(noisy, (ksize, ksize))
gauss_img = cv2.GaussianBlur(noisy, (ksize, ksize), 0)
median_img = cv2.medianBlur(noisy, ksize)

# %%
psnr_raw = cv2.PSNR(clean, noisy)
psnr_box = cv2.PSNR(clean, box_img)
psnr_gauss = cv2.PSNR(clean, gauss_img)
psnr_median = cv2.PSNR(clean, median_img)
print(f"[L1_02] ksize={ksize}")
print(f"  Noisy={psnr_raw:.2f}dB | Box={psnr_box:.2f}dB | "
      f"Gaussian={psnr_gauss:.2f}dB | Median={psnr_median:.2f}dB")

# %%
grid = make_grid_2x2(
    [noisy, box_img, gauss_img, median_img],
    titles=[
        f"입력 Noisy ({psnr_raw:.1f}dB)",
        f"Box k={ksize} ({psnr_box:.1f}dB)",
        f"Gaussian k={ksize} ({psnr_gauss:.1f}dB)",
        f"Median k={ksize} ({psnr_median:.1f}dB)",
    ],
)
out_dir = get_output_dir("ch04")
out_path = show_image(
    "L1_02_blur_gaussian_median",
    grid,
    save_path=out_dir / "l1_02_blur_compare_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

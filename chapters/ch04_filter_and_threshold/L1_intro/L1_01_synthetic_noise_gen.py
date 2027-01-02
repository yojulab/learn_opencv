# %% [markdown]
# # L1_01. 합성 노이즈 생성 (Gaussian & Salt & Pepper)
# 기준 부품 영상에 가우시안 노이즈, 소금-후추 임펄스 노이즈, 혼합 노이즈를 생성하고 PSNR을 측정합니다.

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
parser = argparse.ArgumentParser(description="Gaussian & Salt-Pepper 합성 노이즈 생성기")
parser.add_argument("--sigma", type=float, default=18.0, help="가우시안 노이즈 표준편차")
parser.add_argument("--sp-prob", type=float, default=0.02, help="소금-후추 노이즈 비율(0~1)")
parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
# np.random.default_rng(seed): 재현 가능한 난수 생성기
rng = np.random.default_rng(args.seed)
samples_dir = ensure_samples()
# OpenCV imread() 결과: (H, W, 3) uint8 BGR 이미지
clean = cv2.imread(str(samples_dir / "reference_clean_part.png"))
if clean is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# 가우시안 노이즈: float32로 연산 후 [0, 255] 클리핑해 uint8 랩어라운드를 방지합니다.
gauss_noise = rng.normal(0.0, args.sigma, size=clean.shape)
noisy_gauss = np.clip(clean.astype(np.float32) + gauss_noise, 0, 255).astype(np.uint8)

# 소금-후추(Salt & Pepper) 임펄스 노이즈: 무작위 픽셀의 절반을 255, 절반을 0으로 설정
noisy_sp = clean.copy()
h, w = clean.shape[:2]
n_sp = int(h * w * args.sp_prob)
ys = rng.integers(0, h, size=n_sp)
xs = rng.integers(0, w, size=n_sp)
noisy_sp[ys[: n_sp // 2], xs[: n_sp // 2]] = 255
noisy_sp[ys[n_sp // 2 :], xs[n_sp // 2 :]] = 0

# 혼합 노이즈: 가우시안 위에 소금-후추 노이즈를 추가로 주입
noisy_mix = noisy_gauss.copy()
noisy_mix[ys[: n_sp // 2], xs[: n_sp // 2]] = 255
noisy_mix[ys[n_sp // 2 :], xs[n_sp // 2 :]] = 0

# %%
# PSNR(dB): 원본 대비 오차의 로그 비율로, 값이 클수록 원본에 가깝습니다.
psnr_gauss = cv2.PSNR(clean, noisy_gauss)
psnr_sp = cv2.PSNR(clean, noisy_sp)
psnr_mix = cv2.PSNR(clean, noisy_mix)
print(f"[L1_01] sigma={args.sigma}, sp_prob={args.sp_prob}, seed={args.seed}")
print(f"  PSNR - Gaussian={psnr_gauss:.2f} dB, S&P={psnr_sp:.2f} dB, Mixed={psnr_mix:.2f} dB")

# %%
grid = make_grid_2x2(
    [clean, noisy_gauss, noisy_sp, noisy_mix],
    titles=[
        "원본 Clean",
        f"Gaussian (PSNR={psnr_gauss:.1f}dB)",
        f"Salt & Pepper (PSNR={psnr_sp:.1f}dB)",
        f"Mixed Noise (PSNR={psnr_mix:.1f}dB)",
    ],
)
out_dir = get_output_dir("ch04")
out_path = show_image(
    "L1_01_synthetic_noise_gen",
    grid,
    save_path=out_dir / "l1_01_noise_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

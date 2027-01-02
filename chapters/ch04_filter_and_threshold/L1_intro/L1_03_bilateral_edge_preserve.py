# %% [markdown]
# # L1_03. Bilateral 필터 에지 보존 파라미터 스윕
# 거리 가중치(`sigmaSpace`)와 픽셀값 차이 가중치(`sigmaColor`) 조합으로 경계선 보존 효과를 확인합니다.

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
parser = argparse.ArgumentParser(description="Bilateral 필터 파라미터 스윕")
parser.add_argument("--diameter", type=int, default=9, help="필터 직경 d")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
clean = cv2.imread(str(samples_dir / "reference_clean_part.png"))
noisy = cv2.imread(str(samples_dir / "noisy_part.png"))
if clean is None or noisy is None:
    raise FileNotFoundError("필수 샘플 이미지를 불러오지 못했습니다.")

# 가우시안 비교 기준선 + Bilateral 2종
# sigmaColor가 클수록 밝기 차이가 큰 픽셀까지 섞여 엣지가 더 부드러워집니다.
# sigmaSpace가 클수록 공간적으로 멀리 떨어진 픽셀까지 평활화에 참여합니다.
gauss_ref = cv2.GaussianBlur(noisy, (5, 5), 0)
bilat_mild = cv2.bilateralFilter(noisy, args.diameter, sigmaColor=35, sigmaSpace=35)
bilat_strong = cv2.bilateralFilter(noisy, args.diameter, sigmaColor=90, sigmaSpace=90)

# %%
print(f"[L1_03] diameter={args.diameter}")
for name, res in [
    ("Gaussian 5x5", gauss_ref),
    ("Bilateral (35,35)", bilat_mild),
    ("Bilateral (90,90)", bilat_strong),
]:
    print(f"  {name:18s}: PSNR={cv2.PSNR(clean, res):.2f} dB")

# %%
grid = make_grid_2x2(
    [noisy, gauss_ref, bilat_mild, bilat_strong],
    titles=[
        f"Noisy ({cv2.PSNR(clean, noisy):.1f}dB)",
        f"Gaussian 5x5 ({cv2.PSNR(clean, gauss_ref):.1f}dB)",
        f"Bilateral s=35 ({cv2.PSNR(clean, bilat_mild):.1f}dB)",
        f"Bilateral s=90 ({cv2.PSNR(clean, bilat_strong):.1f}dB)",
    ],
)
out_dir = get_output_dir("ch04")
out_path = show_image(
    "L1_03_bilateral_edge_preserve",
    grid,
    save_path=out_dir / "l1_03_bilateral_sweep_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

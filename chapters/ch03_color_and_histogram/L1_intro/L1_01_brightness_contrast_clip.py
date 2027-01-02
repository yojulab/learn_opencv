# %% [markdown]
# # L1_01. 밝기·명암비 조절과 오버플로우 클리핑
# `uint8` 단순 덧셈의 랩어라운드(overflow) 현상과 `cv2.convertScaleAbs` / `np.clip` 안전 보정을 비교합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

# 스크립트(.py)와 노트북(.ipynb) 양쪽에서 저장소 루트를 찾아 sys.path에 추가합니다.
_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="밝기/명암비 보정 및 클리핑 비교")
# 선형 변환 공식: out = alpha * img + beta (alpha: 대비 배율, beta: 밝기 이동량)
parser.add_argument("--alpha", type=float, default=1.35, help="명암비 배율(alpha)")
parser.add_argument("--beta", type=int, default=45, help="밝기 오프셋(beta)")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img_path = samples_dir / "lowlight_backlit_part.png"
# OpenCV imread() 결과: (H, W, 3) uint8 BGR 배열 (값 범위 0~255)
img = cv2.imread(str(img_path))
if img is None:
    raise FileNotFoundError(f"이미지를 불러오지 못했습니다: {img_path}")

# uint8 단순 덧셈: 255를 넘으면 0부터 다시 도는 랩어라운드(예: 240+45=29) 오류가 발생합니다.
naive_wrap = (img + np.uint8(max(0, min(255, args.beta)))).astype(np.uint8)
# cv2.convertScaleAbs: |alpha * src + beta| 계산 후 포화(saturate) 캐스팅으로 255에 고정합니다.
scale_abs = cv2.convertScaleAbs(img, alpha=args.alpha, beta=args.beta)
# np.clip: float32로 확장해 안전하게 연산한 뒤 [0, 255]로 잘라 uint8로 되돌립니다.
np_clipped = np.clip(img.astype(np.float32) * args.alpha + args.beta, 0, 255).astype(np.uint8)

# %%
mean_diff = float(np.mean(np.abs(scale_abs.astype(np.float32) - np_clipped.astype(np.float32))))
print(f"[L1_01] alpha={args.alpha}, beta={args.beta}")
print(f"  원본 평균={img.mean():.2f}, std={img.std():.2f}")
print(f"  단순 덧셈(wrap) 평균={naive_wrap.mean():.2f}")
print(f"  convertScaleAbs 평균={scale_abs.mean():.2f}, np.clip 평균={np_clipped.mean():.2f}")
print(f"  convertScaleAbs vs np.clip 평균 절대차={mean_diff:.4f}")

# %%
grid = make_grid_2x2(
    [img, naive_wrap, scale_abs, np_clipped],
    titles=[
        f"원본 (mean={img.mean():.1f})",
        f"단순 +beta 랩어라운드 ({naive_wrap.mean():.1f})",
        f"convertScaleAbs ({scale_abs.mean():.1f})",
        f"float32 + np.clip ({np_clipped.mean():.1f})",
    ],
)
out_dir = get_output_dir("ch03")
out_path = show_image(
    "L1_01_brightness_contrast_clip",
    grid,
    save_path=out_dir / "l1_01_brightness_contrast_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

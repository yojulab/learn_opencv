# %% [markdown]
# # L1_01. 리사이즈 보간법 비교 (`INTER_AREA`, `INTER_LINEAR`, `INTER_CUBIC`)
#
# 축소 후 재확대(다운샘플→업샘플) 라운드트립을 통해 각 보간법의 에일리어싱 억제력과
# 선명도 차이를 2x2 비교 그리드로 확인합니다.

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
parser = argparse.ArgumentParser(description="리사이즈 보간법 비교")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
parser.add_argument("--scale", type=float, default=0.25)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch02")
img = cv2.imread(str(samples_dir / "tilted_panel.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("tilted_panel.png 로드 실패")

# %%
h, w = img.shape[:2]
small_size = (max(1, int(w * args.scale)), max(1, int(h * args.scale)))

# 글자 영역 중심으로 크롭하여 확대 비교
roi = img[140:340, 220:460]
methods = {
    "INTER_AREA": cv2.INTER_AREA,
    "INTER_LINEAR": cv2.INTER_LINEAR,
    "INTER_CUBIC": cv2.INTER_CUBIC,
}

reconstructed: dict[str, np.ndarray] = {}
for name, interp in methods.items():
    down = cv2.resize(img, small_size, interpolation=interp)
    up = cv2.resize(down, (w, h), interpolation=interp)
    mae = float(np.mean(np.abs(img.astype(np.float32) - up.astype(np.float32))))
    print(f"[{name:12s}] round-trip MAE = {mae:.2f}")
    reconstructed[name] = up[140:340, 220:460]

# %%
grid = make_grid_2x2(
    [roi, reconstructed["INTER_AREA"], reconstructed["INTER_LINEAR"], reconstructed["INTER_CUBIC"]],
    titles=["원본 ROI", "INTER_AREA", "INTER_LINEAR", "INTER_CUBIC"],
    tile_size=(400, 300),
)
saved = show_image(
    "ch02_l1_01_resize_interpolations",
    grid,
    save_path=out_dir / "L1_01_resize_interpolations.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

# %% [markdown]
# # L1-03: Albumentations 2.x 기본 광학·기하 증강 비교
#
# Albumentations 2.x 표준 `A.Affine`, `A.HorizontalFlip`,
# `A.RandomBrightnessContrast`, `A.GaussianBlur`를 개별 적용해 2x2 그리드로 비교합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import albumentations as A
import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir, set_seed
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="Albumentations 2.x 기본 증강 그리드")
parser.add_argument("--image", type=str, default=None, help="입력 이미지 경로")
parser.add_argument("--seed", type=int, default=42, help="난수 시드")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
set_seed(args.seed)
samples_dir = ensure_samples()
img_path = Path(args.image) if args.image else samples_dir / "reference_clean_part.png"
out_dir = get_output_dir("ch07")

bgr = cv2.imread(str(img_path))
if bgr is None:
    raise FileNotFoundError(f"이미지를 읽을 수 없습니다: {img_path}")
rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

transforms = [
    ("HorizontalFlip", A.HorizontalFlip(p=1.0)),
    ("Affine(rotate/scale)", A.Affine(scale=(0.88, 1.12), rotate=(-18, 18), p=1.0)),
    ("BrightnessContrast", A.RandomBrightnessContrast(brightness_limit=0.35, contrast_limit=0.35, p=1.0)),
    ("GaussianBlur", A.GaussianBlur(blur_limit=(5, 7), p=1.0)),
]

aug_images = []
aug_titles = []
for name, tfm in transforms:
    augmented = tfm(image=rgb)["image"]
    aug_images.append(cv2.cvtColor(augmented, cv2.COLOR_RGB2BGR))
    aug_titles.append(name)

# %%
grid = make_grid_2x2(aug_images, titles=aug_titles, tile_size=(380, 285))
out_path = show_image(
    "ch07_L1_03_albumentations_basic",
    grid,
    save_path=out_dir / "L1_03_albumentations_basic.png",
    view_mode=args.view_mode,
)
print(f"[L1-03] Albumentations {A.__version__} 기본 증강 완료 -> {out_path}")

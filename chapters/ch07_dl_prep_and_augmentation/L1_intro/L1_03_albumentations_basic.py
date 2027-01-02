# %% [markdown]
# # L1-03: AlbumentationsX 기본 광학·기하 증강 비교
#
# AlbumentationsX(2.7.x, 설치: `pip install albumentationsx`, 임포트: `albumentations as A`)의
# 표준 `A.Affine`, `A.HorizontalFlip`, `A.RandomBrightnessContrast`, `A.GaussianBlur`를
# 개별 적용해 2x2 그리드로 비교합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# AlbumentationsX는 기존 `albumentations` 네임스페이스를 그대로 유지합니다.
import albumentations as A
import cv2

# 스크립트 직접 실행과 Jupyter 노트북 실행 모두에서 저장소 루트를 안전하게 찾습니다.
_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir, set_seed
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image

# %%
# CLI 인자 파서: Jupyter 환경의 알 수 없는 인자 오류를 막기 위해 parse_known_args() 사용
parser = argparse.ArgumentParser(description="AlbumentationsX 기본 증강 그리드")
parser.add_argument("--image", type=str, default=None, help="입력 이미지 경로")
parser.add_argument("--seed", type=int, default=42, help="난수 시드")
# auto: X11 GUI 프로브로 자동 판별 / head: 창 출력 / headless: 파일 저장 전용
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
# 난수 시드를 고정해 재실행 시 동일한 증강 결과를 재현합니다.
set_seed(args.seed)
samples_dir = ensure_samples()
img_path = Path(args.image) if args.image else samples_dir / "reference_clean_part.png"
out_dir = get_output_dir("ch07")

# cv2.imread()는 (H, W, 3) shape, uint8 dtype, BGR 채널 순서로 이미지를 반환합니다.
bgr = cv2.imread(str(img_path))
if bgr is None:
    # 경로 오류나 손상 파일은 None을 반환하므로 즉시 예외를 발생시켜 원인을 알립니다.
    raise FileNotFoundError(f"이미지를 읽을 수 없습니다: {img_path}")
# AlbumentationsX는 RGB 채널 순서를 기대하므로 BGR -> RGB로 변환합니다.
rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

# AlbumentationsX 2.7.7 표준 시그니처 사용:
# - RandomBrightnessContrast: brightness_range, contrast_range 튜플 지정
# - GaussianBlur: blur_range=(min_k, max_k) 홀수 커널 범위 지정
# - p=1.0: 비교 시각화 목적이므로 각 증강을 100% 확률로 적용
transforms = [
    ("HorizontalFlip", A.HorizontalFlip(p=1.0)),
    ("Affine(rotate/scale)", A.Affine(scale=(0.88, 1.12), rotate=(-18, 18), p=1.0)),
    (
        "BrightnessContrast",
        A.RandomBrightnessContrast(
            brightness_range=(-0.35, 0.35),
            contrast_range=(-0.35, 0.35),
            p=1.0,
        ),
    ),
    ("GaussianBlur", A.GaussianBlur(blur_range=(5, 7), p=1.0)),
]

aug_images = []
aug_titles = []
for name, tfm in transforms:
    # 반환 딕셔너리의 "image"는 입력과 동일한 RGB uint8 (H, W, 3) 배열입니다.
    augmented = tfm(image=rgb)["image"]
    # OpenCV 저장/그리드 합성 함수는 BGR 채널 순서를 기대하므로 다시 BGR로 변환합니다.
    aug_images.append(cv2.cvtColor(augmented, cv2.COLOR_RGB2BGR))
    aug_titles.append(name)

# %%
# 4개의 증강 결과를 (380, 285) 타일 크기의 2x2 비교 그리드로 합성합니다.
grid = make_grid_2x2(aug_images, titles=aug_titles, tile_size=(380, 285))
# view_mode에 따라 GUI 창 표시 또는 PNG 파일 저장 후 최종 저장 경로를 반환합니다.
out_path = show_image(
    "ch07_L1_03_albumentations_basic",
    grid,
    save_path=out_dir / "L1_03_albumentations_basic.png",
    view_mode=args.view_mode,
)
print(f"[L1-03] AlbumentationsX {A.__version__} 기본 증강 완료 -> {out_path}")

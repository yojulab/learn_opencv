# %% [markdown]
# # L1_02. 크롭(슬라이싱), 반전(`cv2.flip`), 회전(`getRotationMatrix2D` + `warpAffine`)
#
# NumPy 슬라이싱은 복사 없이 뷰를 반환하므로 원본 보존이 필요하면 `.copy()`를 호출합니다.
# 회전 행렬의 중심점·각도·스케일 인자로 영상을 원하는 각도만큼 회전시킵니다.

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
parser = argparse.ArgumentParser(description="크롭, 반전, 회전 기하 변환")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
# 양수 각도는 반시계 방향(CCW) 회전을 의미합니다.
parser.add_argument("--angle", type=float, default=18.0)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch02")
# OpenCV imread() 결과: (H, W, 3) uint8 BGR 배열
img = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
h, w = img.shape[:2]
# 슬라이싱 순서는 [y_start:y_end, x_start:x_end]. .copy()로 원본과의 메모리 공유를 끊습니다.
cropped = img[90:390, 110:530].copy()
# cv2.flip flipCode: 1=좌우 반전, 0=상하 반전, -1=상하좌우 동시 반전
flipped_h = cv2.flip(img, 1)

# 회전 중심(x, y), 회전 각도(deg), 축소 비율(scale=0.92로 모서리 잘림 완화)
center = (w / 2.0, h / 2.0)
rot_mat = cv2.getRotationMatrix2D(center, angle=args.angle, scale=0.92)
# warpAffine의 출력 크기는 (width, height) 순서, borderValue는 BGR 빈 영역 채움색입니다.
rotated = cv2.warpAffine(img, rot_mat, (w, h), borderValue=(40, 44, 52))

print(f"원본 shape={img.shape}, 크롭 shape={cropped.shape}, 회전 각도={args.angle} deg")

# %%
grid = make_grid_2x2(
    [img, cropped, flipped_h, rotated],
    titles=["원본", "슬라이싱 크롭", "좌우 반전 (flip=1)", f"회전 ({args.angle:.0f} deg)"],
    tile_size=(400, 300),
)
saved = show_image(
    "ch02_l1_02_crop_flip_rotate",
    grid,
    save_path=out_dir / "L1_02_crop_flip_rotate.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

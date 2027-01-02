# %% [markdown]
# # L1_03. 3점 아핀 변환 (`cv2.getAffineTransform` + `cv2.warpAffine`)
#
# 아핀 변환은 평행성을 보존하며 3쌍의 대응점으로 `2x3` 행렬을 계산합니다.
# 이동·회전·스케일·전단(Shear)을 동시에 표현할 수 있습니다.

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
from shared.grid_utils import make_side_by_side
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="3점 아핀 변환")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch02")
# OpenCV imread() 결과: (H, W, 3) uint8 BGR 이미지
img = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
h, w = img.shape[:2]
# getAffineTransform()은 반드시 float32 dtype의 (3, 2) 좌표 배열 2개를 요구합니다.
src_pts = np.float32([[110, 90], [530, 90], [110, 390]])
dst_pts = np.float32([[140, 110], [540, 65], [95, 385]])

# 3쌍의 대응점으로 자유도 6인 2x3 아핀 변환 행렬을 계산합니다.
mat = cv2.getAffineTransform(src_pts, dst_pts)
# 출력 캔버스 크기는 (width, height) 순서이며, 범위를 벗어난 영역은 BGR 회색으로 채웁니다.
warped = cv2.warpAffine(img, mat, (w, h), borderValue=(36, 40, 48))

# 변환 전후 기준 3점을 각각 노란색/초록색 원으로 표시해 대응 관계를 시각화합니다.
vis_src = img.copy()
vis_dst = warped.copy()
for pt in src_pts:
    cv2.circle(vis_src, (int(pt[0]), int(pt[1])), 8, (0, 220, 255), -1)
for pt in dst_pts:
    cv2.circle(vis_dst, (int(pt[0]), int(pt[1])), 8, (80, 240, 120), -1)

print("Affine 2x3 matrix:\n", np.round(mat, 4))

# %%
panel = make_side_by_side(
    vis_src,
    vis_dst,
    titles=("원본 (기준 3점)", "아핀 변환 결과"),
    tile_size=(480, 360),
)
saved = show_image(
    "ch02_l1_03_affine_transform",
    panel,
    save_path=out_dir / "L1_03_affine_transform.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

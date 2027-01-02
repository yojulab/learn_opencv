# %% [markdown]
# # L1_04. 4점 투시 변환 / 호모그래피 (`getPerspectiveTransform` + `warpPerspective`)
#
# 투시 변환은 `3x3` 호모그래피 행렬로 기울어진 평면(계기판·문서)을 정면 직사각형으로 복원합니다.
# 반드시 **좌상(TL) → 우상(TR) → 우하(BR) → 좌하(BL)** 순서를 일치시켜야 합니다.

# %%
from __future__ import annotations

import argparse
import json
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
parser = argparse.ArgumentParser(description="4점 투시 변환(호모그래피)")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch02")

# OpenCV imread() 결과: (H, W, 3) uint8 BGR 이미지
img = cv2.imread(str(samples_dir / "tilted_panel.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("tilted_panel.png 로드 실패")

# JSON에 저장된 기울어진 계기판의 4개 꼭짓점(TL, TR, BR, BL)을 float32로 로드합니다.
meta = json.loads((samples_dir / "panel_corners.json").read_text(encoding="utf-8"))
src_pts = np.float32(meta["corners_tl_tr_br_bl"])

# %%
# 복원할 정면 직사각형 크기 (width=380, height=260) 및 동일 순서(TL->TR->BR->BL)의 목표 좌표
out_w, out_h = 380, 260
dst_pts = np.float32([[0, 0], [out_w - 1, 0], [out_w - 1, out_h - 1], [0, out_h - 1]])

# 4쌍 대응점으로 자유도 8인 3x3 호모그래피(투시 변환) 행렬을 계산합니다.
homography = cv2.getPerspectiveTransform(src_pts, dst_pts)
# 원근 왜곡을 제거해 정면 뷰 (out_h, out_w, 3) uint8 BGR 이미지를 생성합니다.
rectified = cv2.warpPerspective(img, homography, (out_w, out_h))

vis_src = img.copy()
# cv2.polylines()는 (N, 1, 2) shape의 int32 꼭짓점 배열을 기대합니다.
poly = src_pts.astype(np.int32).reshape((-1, 1, 2))
cv2.polylines(vis_src, [poly], True, (0, 220, 255), 3)
for idx, pt in enumerate(src_pts):
    cv2.circle(vis_src, (int(pt[0]), int(pt[1])), 7, (60, 80, 255), -1)
    cv2.putText(
        vis_src,
        str(idx),
        (int(pt[0]) + 8, int(pt[1]) - 6),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2,
    )

print("Homography 3x3:\n", np.round(homography, 5))

# %%
panel = make_side_by_side(
    vis_src,
    rectified,
    titles=("기울어진 원본 (4점)", "투시 보정 정면 뷰"),
    tile_size=(480, 360),
)
saved = show_image(
    "ch02_l1_04_perspective_homography",
    panel,
    save_path=out_dir / "L1_04_perspective_homography.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

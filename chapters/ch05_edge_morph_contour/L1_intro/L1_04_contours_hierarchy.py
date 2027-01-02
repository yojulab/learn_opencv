# %% [markdown]
# # L1_04. 윤곽선 검출(`findContours`) 및 계층(hierarchy) 통계
# `RETR_TREE` 모드로 외곽·내부 윤곽선을 추출하고 면적 필터링 및 계층 구조를 분석합니다.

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
parser = argparse.ArgumentParser(description="윤곽선 검출 및 계층(hierarchy) 분석")
parser.add_argument("--min-area", type=float, default=400.0, help="최소 윤곽선 면적(px)")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "reference_clean_part.png"))
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 140)
# 끊어진 에지 선분을 연결해 닫힌 윤곽선(closed contour)으로 만들기 위해 Closing 적용
closed = cv2.morphologyEx(
    edges,
    cv2.MORPH_CLOSE,
    cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)),
)

# RETR_TREE: 부모-자식 포함 관계 전체 반환 / RETR_EXTERNAL: 최외곽 윤곽선만 반환
contours, hierarchy = cv2.findContours(closed, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
ext_cnts, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

# %%
# hierarchy[0][i] = [Next, Previous, First_Child, Parent] (Parent==-1이면 최상위 루트)
hier_arr = hierarchy[0] if hierarchy is not None else np.empty((0, 4), dtype=np.int32)
valid_tree = [
    (i, c) for i, c in enumerate(contours) if cv2.contourArea(c) >= args.min_area
]
root_count = sum(1 for i, _ in valid_tree if int(hier_arr[i][3]) == -1)
child_count = len(valid_tree) - root_count

print(f"[L1_04] 전체 TREE 윤곽선={len(contours)}, min_area={args.min_area} 필터 후={len(valid_tree)}")
print(
    f"  최상위(parent=-1)={root_count}, 자식(parent>=0)={child_count}, "
    f"RETR_EXTERNAL={len(ext_cnts)}"
)

# %%
vis_tree = img.copy()
for i, cnt in valid_tree:
    color = (0, 220, 80) if int(hier_arr[i][3]) == -1 else (255, 160, 40)
    cv2.drawContours(vis_tree, [cnt], -1, color, 2)

vis_ext = img.copy()
kept_ext = [c for c in ext_cnts if cv2.contourArea(c) >= args.min_area]
cv2.drawContours(vis_ext, kept_ext, -1, (40, 80, 255), 3)

grid = make_grid_2x2(
    [img, closed, vis_tree, vis_ext],
    titles=[
        "원본 BGR",
        "Canny + Closing 마스크",
        f"RETR_TREE ({len(valid_tree)}개: 초록=루트/파랑=자식)",
        f"RETR_EXTERNAL ({len(kept_ext)}개)",
    ],
)
out_dir = get_output_dir("ch05")
out_path = show_image(
    "L1_04_contours_hierarchy",
    grid,
    save_path=out_dir / "l1_04_contours_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

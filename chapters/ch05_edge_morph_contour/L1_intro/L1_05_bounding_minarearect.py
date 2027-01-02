# %% [markdown]
# # L1_05. 축 정렬 박스(`boundingRect`) vs 최소 회전 박스(`minAreaRect`)
# 기울어진 패널(`tilted_panel.png`)에서 축 정렬 박스 대비 회전 박스의 면적 효율을 비교합니다.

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
parser = argparse.ArgumentParser(description="boundingRect vs minAreaRect 비교")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "tilted_panel.png"))
if img is None:
    raise FileNotFoundError("tilted_panel.png 로드 실패")
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
_, mask = cv2.threshold(gray, 80, 255, cv2.THRESH_BINARY)
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
if not contours:
    raise RuntimeError("검출된 윤곽선이 없습니다.")
target = max(contours, key=cv2.contourArea)

# %%
x, y, w, h = cv2.boundingRect(target)
aabb_area = float(w * h)
rot_rect = cv2.minAreaRect(target)
rot_w, rot_h = rot_rect[1]
obb_area = float(rot_w * rot_h)
cnt_area = float(cv2.contourArea(target))
box_pts = np.int32(cv2.boxPoints(rot_rect))

print(f"[L1_05] contour_area={cnt_area:.1f}")
print(f"  boundingRect: ({x},{y},{w},{h}), area={aabb_area:.1f}, fill={cnt_area / aabb_area:.3f}")
print(f"  minAreaRect : angle={rot_rect[2]:.2f} deg, area={obb_area:.1f}, fill={cnt_area / obb_area:.3f}")

# %%
vis_aabb = img.copy()
cv2.rectangle(vis_aabb, (x, y), (x + w, y + h), (0, 200, 255), 3)

vis_obb = img.copy()
cv2.drawContours(vis_obb, [box_pts], 0, (40, 230, 80), 3)

panel = make_side_by_side(
    vis_aabb,
    vis_obb,
    titles=(
        f"boundingRect (fill={cnt_area / aabb_area:.2f})",
        f"minAreaRect (angle={rot_rect[2]:.1f}°, fill={cnt_area / obb_area:.2f})",
    ),
)
out_dir = get_output_dir("ch05")
out_path = show_image(
    "L1_05_bounding_minarearect",
    panel,
    save_path=out_dir / "l1_05_rect_compare_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

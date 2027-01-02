# %% [markdown]
# # L1_02. Canny 에지 검출기 임계값 스윕
# 가우시안 평활화 후 히스테리시스 임계값(`t1`, `t2`) 조합에 따른 에지 밀도 변화를 비교합니다.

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
parser = argparse.ArgumentParser(description="Canny 에지 임계값 스윕")
parser.add_argument("--blur-ksize", type=int, default=5, help="사전 가우시안 블러 홀수 커널 크기")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]
bk = args.blur_ksize if args.blur_ksize % 2 == 1 else args.blur_ksize + 1

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"))
if img is None:
    raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
# Canny는 노이즈에 민감하므로 사전 가우시안 블러로 거짓 에지를 억제합니다.
blurred = cv2.GaussianBlur(gray, (bk, bk), 0)

# 히스테리시스 임계값(threshold1=약한 경계, threshold2=강한 경계) 3단계 비교
pairs = [(30, 90), (60, 150), (100, 220)]
edges_list = [cv2.Canny(blurred, t1, t2) for t1, t2 in pairs]

# %%
for (t1, t2), e in zip(pairs, edges_list, strict=True):
    pct = float(np.mean(e > 0) * 100.0)
    print(f"[L1_02] Canny({t1:3d}, {t2:3d}): edge 픽셀 비율={pct:.2f}%")

# %%
grid = make_grid_2x2(
    [blurred, *edges_list],
    titles=[
        f"입력 Gray + Blur({bk})",
        f"Canny (30, 90) - {np.mean(edges_list[0] > 0) * 100:.1f}%",
        f"Canny (60, 150) - {np.mean(edges_list[1] > 0) * 100:.1f}%",
        f"Canny (100, 220) - {np.mean(edges_list[2] > 0) * 100:.1f}%",
    ],
)
out_dir = get_output_dir("ch05")
out_path = show_image(
    "L1_02_canny_edge_detector",
    grid,
    save_path=out_dir / "l1_02_canny_sweep_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

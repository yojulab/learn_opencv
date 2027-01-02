# %% [markdown]
# # L1_03. 모폴로지 연산 (Erosion / Dilation / Opening / Closing)
# 노이즈가 섞인 이진 마스크에 4가지 대표 모폴로지 연산을 적용해 정제 효과를 비교합니다.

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
parser = argparse.ArgumentParser(description="모폴로지 4종 연산 비교")
parser.add_argument("--ksize", type=int, default=5, help="구조 요소 커널 크기")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
# 모폴로지 연산용 이진 마스크 생성을 위해 처음부터 IMREAD_GRAYSCALE로 로드합니다.
noisy = cv2.imread(str(samples_dir / "noisy_part.png"), cv2.IMREAD_GRAYSCALE)
if noisy is None:
    raise FileNotFoundError("noisy_part.png 로드 실패")

_, binary = cv2.threshold(noisy, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
# MORPH_ELLIPSE: 사각형 커널보다 원형/곡선 부품 윤곽을 자연스럽게 유지합니다.
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (args.ksize, args.ksize))

# - Erosion(침식): 전경 경계를 깎아 작은 흰색 잡음 제거
# - Dilation(팽창): 전경 경계를 확장해 끊어진 영역 연결
# - Opening(침식->팽창): 원래 크기를 유지하며 외부 점 노이즈 제거
# - Closing(팽창->침식): 원래 크기를 유지하며 내부 검은 구멍 메움
eroded = cv2.erode(binary, kernel, iterations=1)
dilated = cv2.dilate(binary, kernel, iterations=1)
opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
closed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

# %%
for label, m in [
    ("Binary(Otsu)", binary),
    ("Erode", eroded),
    ("Dilate", dilated),
    ("Open", opened),
    ("Close", closed),
]:
    print(f"[L1_03] {label:14s}: 전경 비율={np.mean(m > 0) * 100.0:.2f}%")

# %%
grid = make_grid_2x2(
    [eroded, dilated, opened, closed],
    titles=[
        f"Erosion (k={args.ksize})",
        f"Dilation (k={args.ksize})",
        "Opening (점 노이즈 제거)",
        "Closing (내부 구멍 메움)",
    ],
)
out_dir = get_output_dir("ch05")
out_path = show_image(
    "L1_03_morphology_erode_dilate",
    grid,
    save_path=out_dir / "l1_03_morphology_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

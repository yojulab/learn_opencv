# %% [markdown]
# # L1_05. 기본 도형 그리기와 Pillow 기반 한글 텍스트 오버레이
#
# OpenCV의 `cv2.rectangle`·`cv2.circle`·`cv2.line`은 빠른 주석 그리기에 적합하지만,
# `cv2.putText`는 한글을 `???`로 깨뜨립니다. `shared.grid_utils.draw_korean_text`로
# Pillow 폰트 렌더링을 결합해 깔끔한 검사 라벨을 생성합니다.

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
from shared.grid_utils import draw_korean_text
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="도형 드로잉 및 Pillow 한글 텍스트 오버레이")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch01")
img = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
canvas = img.copy()
# 검사 영역 사각형, 중심원, 기준선
cv2.rectangle(canvas, (110, 90), (530, 390), (60, 210, 120), 2)
cv2.circle(canvas, (320, 240), 48, (35, 195, 255), 2)
cv2.line(canvas, (110, 240), (530, 240), (240, 180, 60), 1)
cv2.line(canvas, (320, 90), (320, 390), (240, 180, 60), 1)

# ASCII 전용 cv2.putText 비교
cv2.putText(canvas, "ROI OK", (118, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (80, 240, 140), 2)

# Pillow 한글 오버레이
canvas = draw_korean_text(
    canvas,
    "검사 결과: 정상 (기준 마커 4개 확인)",
    pos=(16, 16),
    font_size=20,
    color_bgr=(255, 255, 255),
    bg_bgr=(15, 23, 42),
)
canvas = draw_korean_text(
    canvas,
    "적색 마커",
    pos=(148, 120),
    font_size=15,
    color_bgr=(255, 235, 235),
    bg_bgr=(30, 30, 140),
)
canvas = draw_korean_text(
    canvas,
    "녹색 마커",
    pos=(402, 120),
    font_size=15,
    color_bgr=(235, 255, 235),
    bg_bgr=(30, 110, 40),
)

# %%
saved = show_image(
    "ch01_l1_05_draw_shapes_korean_text",
    np.asarray(canvas),
    save_path=out_dir / "L1_05_draw_shapes_korean_text.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

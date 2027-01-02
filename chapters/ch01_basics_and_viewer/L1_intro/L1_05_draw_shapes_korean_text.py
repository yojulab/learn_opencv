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

# 실행 위치에 상관없이 pyproject.toml이 위치한 저장소 루트를 sys.path에 추가합니다.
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
# OpenCV 기본 형식: (H, W, 3) uint8 BGR
img = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
# OpenCV 도형 함수는 배열을 직접(in-place) 수정하므로 copy()로 원본을 보존합니다.
canvas = img.copy()
# 검사 영역 사각형, 중심원, 기준 십자선 (좌표는 (x, y) 순서, 색상은 BGR 튜플)
cv2.rectangle(canvas, (110, 90), (530, 390), (60, 210, 120), 2)
cv2.circle(canvas, (320, 240), 48, (35, 195, 255), 2)
cv2.line(canvas, (110, 240), (530, 240), (240, 180, 60), 1)
cv2.line(canvas, (320, 90), (320, 390), (240, 180, 60), 1)

# ASCII 영문/숫자는 cv2.putText()로 빠르게 그릴 수 있습니다.
cv2.putText(canvas, "ROI OK", (118, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (80, 240, 140), 2)

# 한글은 내부적으로 BGR -> RGB -> Pillow 드로잉 -> BGR로 변환하는 헬퍼를 사용합니다.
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
# 결과 오버레이 이미지를 PNG 파일로 저장하고 뷰어 모드에 따라 표시합니다.
saved = show_image(
    "ch01_l1_05_draw_shapes_korean_text",
    np.asarray(canvas),
    save_path=out_dir / "L1_05_draw_shapes_korean_text.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

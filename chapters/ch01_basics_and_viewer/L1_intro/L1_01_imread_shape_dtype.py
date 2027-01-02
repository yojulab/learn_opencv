# %% [markdown]
# # L1_01. `cv2.imread` 플래그와 배열 메타데이터(`shape`, `dtype`, `nbytes`)
#
# OpenCV는 이미지를 NumPy 배열로 읽으며 기본 형식은 `(H, W, C)`·`uint8`·`BGR` 순서입니다.
# 읽기 플래그(`IMREAD_COLOR`, `IMREAD_GRAYSCALE`, `IMREAD_UNCHANGED`)별 차이를 비교합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

# 스크립트(.py)와 노트북(.ipynb) 양쪽에서 pyproject.toml 위치를 찾아 sys.path에 추가합니다.
_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text, ensure_bgr, make_side_by_side
from shared.viewer import show_image

# %%
# parse_known_args()[0]를 사용해 Jupyter 커널이 붙이는 알 수 없는 인자 충돌을 피합니다.
parser = argparse.ArgumentParser(description="cv2.imread 플래그 및 shape/dtype 비교")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# 샘플 자산이 없으면 자동 생성하고 ch01 산출물 폴더를 확보합니다.
samples_dir = ensure_samples()
out_dir = get_output_dir("ch01")
img_path = samples_dir / "reference_clean_part.png"

# cv2.imread() 주요 플래그:
# - IMREAD_COLOR: 알파 채널을 무시하고 항상 3채널 BGR (H, W, 3)로 로드
# - IMREAD_GRAYSCALE: 단일 채널 명암 (H, W)로 로드 (메모리 약 1/3)
# - IMREAD_UNCHANGED: 원본 채널(알파 포함 가능)과 비트 깊이를 그대로 유지
flags = {
    "IMREAD_COLOR": cv2.IMREAD_COLOR,
    "IMREAD_GRAYSCALE": cv2.IMREAD_GRAYSCALE,
    "IMREAD_UNCHANGED": cv2.IMREAD_UNCHANGED,
}

# %%
loaded: dict[str, np.ndarray] = {}
for name, flag in flags.items():
    arr = cv2.imread(str(img_path), flag)
    # cv2.imread()는 파일이 없거나 손상되면 예외 대신 None을 반환하므로 반드시 확인합니다.
    if arr is None:
        raise FileNotFoundError(f"이미지를 읽지 못했습니다: {img_path}")
    loaded[name] = arr
    # shape=(H, W[, C]), dtype=uint8(0~255), nbytes=실제 메모리 점유 바이트 수
    print(
        f"[{name:16s}] shape={str(arr.shape):14s} "
        f"dtype={arr.dtype} min={arr.min():3d} max={arr.max():3d} nbytes={arr.nbytes:,}"
    )

# %%
color_img = loaded["IMREAD_COLOR"]
gray_img = loaded["IMREAD_GRAYSCALE"]
# 그레이스케일(H, W)은 make_side_by_side 내부의 ensure_bgr()로 3채널에 맞춰 이어 붙입니다.
panel = make_side_by_side(
    color_img,
    gray_img,
    titles=(
        f"COLOR {color_img.shape}",
        f"GRAYSCALE {gray_img.shape}",
    ),
    tile_size=(480, 360),
)
# 한글 깨짐 방지를 위해 Pillow 기반 draw_korean_text()로 메모리 비교 문구를 표시합니다.
panel = draw_korean_text(
    panel,
    f"메모리 비교: COLOR {color_img.nbytes // 1024}KB vs GRAY {gray_img.nbytes // 1024}KB",
    pos=(12, 318),
    font_size=16,
)
# view_mode에 따라 GUI 창 표시 또는 PNG 저장 후 경로를 반환합니다.
saved = show_image(
    "ch01_l1_01_imread_shape_dtype",
    ensure_bgr(panel),
    save_path=out_dir / "L1_01_imread_shape_dtype.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

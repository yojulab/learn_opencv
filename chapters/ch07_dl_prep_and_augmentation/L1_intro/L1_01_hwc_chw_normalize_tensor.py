# %% [markdown]
# # L1-01: BGR → RGB, HWC → CHW, ImageNet 정규화 텐서 변환
#
# OpenCV로 읽은 `(H, W, 3)` `uint8` BGR 이미지를 딥러닝 프레임워크 표준 입력인
# `(1, 3, H, W)` `float32` RGB 정규화 텐서로 변환하고 역정규화 복원을 검증합니다.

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

# ImageNet 사전학습 모델 표준 정규화 상수 (RGB 채널 순서, 0~1 스케일 기준)
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

# %%
parser = argparse.ArgumentParser(description="HWC->CHW 및 ImageNet 정규화 텐서 변환")
parser.add_argument("--image", type=str, default=None, help="입력 이미지 경로")
parser.add_argument("--size", type=int, default=224, help="리사이즈 한 변 길이")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img_path = Path(args.image) if args.image else samples_dir / "reference_clean_part.png"
out_dir = get_output_dir("ch07")

# OpenCV imread() 결과: (H, W, 3) uint8 BGR
bgr = cv2.imread(str(img_path))
if bgr is None:
    raise FileNotFoundError(f"이미지를 읽을 수 없습니다: {img_path}")

# 1) 축소(INTER_AREA) -> 2) BGR→RGB -> 3) 0~1 float32 스케일링 -> 4) 표준화
resized_bgr = cv2.resize(bgr, (args.size, args.size), interpolation=cv2.INTER_AREA)
rgb = cv2.cvtColor(resized_bgr, cv2.COLOR_BGR2RGB)
rgb_f32 = rgb.astype(np.float32) / 255.0
norm_hwc = (rgb_f32 - IMAGENET_MEAN) / IMAGENET_STD
# 5) PyTorch 표준 축 순서 변환: (H, W, C) -> (C, H, W)
chw = np.transpose(norm_hwc, (2, 0, 1))
# 6) 배치 차원(N=1) 추가: (C, H, W) -> (1, C, H, W)
nchw = np.expand_dims(chw, axis=0)

# %%
# 역변환(NCHW -> HWC -> 역정규화 -> RGB->BGR)으로 왕복(roundtrip) 오차를 검증합니다.
inv_hwc = np.transpose(nchw[0], (1, 2, 0))
inv_rgb = np.clip((inv_hwc * IMAGENET_STD + IMAGENET_MEAN) * 255.0, 0, 255).astype(np.uint8)
inv_bgr = cv2.cvtColor(inv_rgb, cv2.COLOR_RGB2BGR)
max_abs_err = int(np.max(np.abs(resized_bgr.astype(np.int16) - inv_bgr.astype(np.int16))))

# 통계 JSON: 변환 전/후 shape·dtype, 채널별 평균/표준편차, 최대 복원 픽셀 오차
stats = {
    "source": str(img_path),
    "input_shape_hwc": list(resized_bgr.shape),
    "input_dtype": str(resized_bgr.dtype),
    "tensor_shape_nchw": list(nchw.shape),
    "tensor_dtype": str(nchw.dtype),
    "channel_means": [round(float(nchw[0, c].mean()), 4) for c in range(3)],
    "channel_stds": [round(float(nchw[0, c].std()), 4) for c in range(3)],
    "roundtrip_max_abs_pixel_err": max_abs_err,
}
stats_path = out_dir / "L1_01_tensor_stats.json"
stats_path.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")

# %%
panel = make_side_by_side(
    resized_bgr,
    inv_bgr,
    titles=(f"원본 BGR {resized_bgr.shape}", f"역정규화 복원 (오차<={max_abs_err})"),
    tile_size=(360, 360),
)
viz_path = show_image(
    "ch07_L1_01_tensor_norm",
    panel,
    save_path=out_dir / "L1_01_tensor_norm.png",
    view_mode=args.view_mode,
)
print(f"[L1-01] 텐서 변환 완료: {resized_bgr.shape} -> {nchw.shape} ({nchw.dtype})")
print(f"[L1-01] 통계 저장: {stats_path}, 시각화: {viz_path}")

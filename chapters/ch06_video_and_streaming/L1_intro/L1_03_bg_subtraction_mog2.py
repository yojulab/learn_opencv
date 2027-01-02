# %% [markdown]
# # L1-03: MOG2 배경 차분(Background Subtraction) 전경 마스크
#
# 고정 카메라 영상에서 `cv2.createBackgroundSubtractorMOG2`로 정적 배경과 이동 객체를
# 분리하고, 원본·전경 마스크·노이즈 제거 마스크·오버레이를 2x2 그리드로 비교합니다.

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
from shared.video_io import open_video_capture
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="MOG2 배경 차분 전경 마스크 추출")
parser.add_argument("--source", type=str, default=None, help="입력 비디오 경로")
parser.add_argument("--target-frame", type=int, default=30, help="시각화할 프레임 인덱스")
parser.add_argument("--var-threshold", type=float, default=25.0, help="MOG2 분산 임계값")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
out_dir = get_output_dir("ch06")

# history: 배경 학습에 사용할 최근 프레임 수
# varThreshold: 픽셀이 배경 모델에서 벗어났다고 판단할 마할라노비스 거리 제곱 임계값
# detectShadows=True: 그림자를 전경(255)과 구분해 회색(127)으로 표시
bg_sub = cv2.createBackgroundSubtractorMOG2(
    history=30,
    varThreshold=args.var_threshold,
    detectShadows=True,
)
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

raw_frame = None
raw_mask = None
clean_mask = None

with open_video_capture(src_path) as cap:
    idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        fg_mask = bg_sub.apply(frame)
        # 그림자(127) 제외하고 순수 전경(255)만 추출
        binary = np.where(fg_mask == 255, 255, 0).astype(np.uint8)
        # Opening으로 미세 잡점을 제거하고 Closing으로 이동 객체 내부 구멍을 메웁니다.
        opened = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        cleaned = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel)

        raw_frame = frame.copy()
        raw_mask = fg_mask.copy()
        clean_mask = cleaned.copy()
        if idx >= args.target_frame:
            break
        idx += 1

# %%
if raw_frame is None or raw_mask is None or clean_mask is None:
    raise RuntimeError(f"비디오 프레임이 비어 있습니다: {src_path}")

overlay = raw_frame.copy()
contours, _ = cv2.findContours(clean_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
fg_pixels = int(np.count_nonzero(clean_mask))
for cnt in contours:
    if cv2.contourArea(cnt) < 150:
        continue
    x, y, w, h = cv2.boundingRect(cnt)
    cv2.rectangle(overlay, (x, y), (x + w, y + h), (40, 230, 60), 2)

grid = make_grid_2x2(
    [raw_frame, raw_mask, clean_mask, overlay],
    titles=["원본 프레임", "MOG2 원시 마스크", "모폴로지 정제 마스크", f"전경 박스 ({fg_pixels} px)"],
    tile_size=(360, 240),
)
out_path = show_image(
    "ch06_L1_03_mog2_bg_subtraction",
    grid,
    save_path=out_dir / "L1_03_mog2_grid.png",
    view_mode=args.view_mode,
)
print(f"[L1-03] 전경 픽셀 수: {fg_pixels}, 저장 경로: {out_path}")

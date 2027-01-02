# %% [markdown]
# # L1-02: YOLO Letterbox 비율 유지 패딩 및 좌표 역변환
#
# 종횡비(aspect ratio)를 왜곡하지 않으면서 정사각형 입력 크기(`640x640`)로 맞추는
# `letterbox_image()`와 추론 박스를 원본 좌표계로 되돌리는 `invert_letterbox_boxes()`를 구현합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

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
def letterbox_image(
    img: np.ndarray,
    new_shape: tuple[int, int] | int = (640, 640),
    color: tuple[int, int, int] = (114, 114, 114),
) -> tuple[np.ndarray, float, tuple[float, float]]:
    """종횡비를 유지하여 리사이즈한 뒤 중앙 회색 여백(114) 패딩을 추가합니다.

    Returns:
        (letterboxed_img, ratio, (dw, dh))
        - `ratio`: 원본→축소 스케일 계수
        - `(dw, dh)`: 좌/상단 여백(절반 패딩)
    """
    shape = img.shape[:2]  # (h, w)
    if isinstance(new_shape, int):
        new_shape = (new_shape, new_shape)
    target_h, target_w = int(new_shape[0]), int(new_shape[1])

    # 가로/세로 축소 비율 중 작은 값을 선택해 이미지가 잘리지 않도록 비율을 유지합니다.
    ratio = min(target_h / shape[0], target_w / shape[1])
    new_unpad = (int(round(shape[1] * ratio)), int(round(shape[0] * ratio)))  # (w, h)
    dw = (target_w - new_unpad[0]) / 2.0
    dh = (target_h - new_unpad[1]) / 2.0

    if shape[::-1] != new_unpad:
        resized = cv2.resize(img, new_unpad, interpolation=cv2.INTER_LINEAR)
    else:
        resized = img.copy()

    # -0.1 / +0.1 반올림 보정으로 홀수 여백에서도 정확한 target_h/target_w 합을 맞춥니다.
    top, bottom = int(round(dh - 0.1)), int(round(dh + 0.1))
    left, right = int(round(dw - 0.1)), int(round(dw + 0.1))
    padded = cv2.copyMakeBorder(
        resized,
        top,
        bottom,
        left,
        right,
        cv2.BORDER_CONSTANT,
        value=color,
    )
    if padded.shape[0] != target_h or padded.shape[1] != target_w:
        padded = cv2.resize(padded, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
    return padded, float(ratio), (float(dw), float(dh))


def invert_letterbox_boxes(
    boxes_xyxy: Sequence[Sequence[float]] | np.ndarray,
    ratio: float,
    pad: tuple[float, float],
    orig_hw: tuple[int, int],
) -> np.ndarray:
    """Letterbox 좌표계 `[x1, y1, x2, y2]` 박스를 원본 이미지 좌표계로 역변환합니다."""
    boxes = np.asarray(boxes_xyxy, dtype=np.float32).reshape(-1, 4).copy()
    if boxes.size == 0:
        return boxes
    dw, dh = float(pad[0]), float(pad[1])
    orig_h, orig_w = int(orig_hw[0]), int(orig_hw[1])

    # 패딩(dw, dh)을 먼저 빼고 축소 비율(ratio)로 나눠 원본 좌표로 되돌립니다.
    boxes[:, [0, 2]] = (boxes[:, [0, 2]] - dw) / ratio
    boxes[:, [1, 3]] = (boxes[:, [1, 3]] - dh) / ratio
    # 부동소수점 오차로 경계를 살짝 넘은 좌표를 [0, orig_w]/[0, orig_h] 안으로 클리핑합니다.
    boxes[:, [0, 2]] = np.clip(boxes[:, [0, 2]], 0.0, float(orig_w))
    boxes[:, [1, 3]] = np.clip(boxes[:, [1, 3]], 0.0, float(orig_h))
    return boxes


# %%
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YOLO Letterbox 비율 유지 패딩 및 좌표 역변환")
    parser.add_argument("--image", type=str, default=None, help="입력 이미지 경로")
    parser.add_argument("--target", type=int, default=640, help="목표 정사각형 크기")
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    samples_dir = ensure_samples()
    img_path = Path(args.image) if args.image else samples_dir / "reference_clean_part.png"
    out_dir = get_output_dir("ch07")

    orig = cv2.imread(str(img_path))
    if orig is None:
        raise FileNotFoundError(f"이미지를 읽을 수 없습니다: {img_path}")

    lb_img, ratio, (dw, dh) = letterbox_image(orig, new_shape=(args.target, args.target))

    # 샘플 박스(원본 -> Letterbox -> 원본 역변환) 왕복 오차 검증
    orig_boxes = np.array([[156, 136, 224, 204], [411, 136, 479, 204]], dtype=np.float32)
    lb_boxes = orig_boxes.copy()
    lb_boxes[:, [0, 2]] = lb_boxes[:, [0, 2]] * ratio + dw
    lb_boxes[:, [1, 3]] = lb_boxes[:, [1, 3]] * ratio + dh
    restored = invert_letterbox_boxes(lb_boxes, ratio, (dw, dh), orig.shape[:2])
    max_err = float(np.max(np.abs(orig_boxes - restored)))

    lb_viz = lb_img.copy()
    for x1, y1, x2, y2 in lb_boxes.astype(int):
        cv2.rectangle(lb_viz, (x1, y1), (x2, y2), (40, 230, 80), 2)

    orig_viz = orig.copy()
    for x1, y1, x2, y2 in restored.astype(int):
        cv2.rectangle(orig_viz, (x1, y1), (x2, y2), (0, 210, 255), 2)

    panel = make_side_by_side(
        lb_viz,
        orig_viz,
        titles=(
            f"Letterbox {lb_img.shape[:2]} (pad={dw:.0f},{dh:.0f})",
            f"역변환 복원 (err={max_err:.3f})",
        ),
        tile_size=(400, 400),
    )
    out_path = show_image(
        "ch07_L1_02_letterbox",
        panel,
        save_path=out_dir / "L1_02_letterbox.png",
        view_mode=args.view_mode,
    )
    print(f"[L1-02] ratio={ratio:.4f}, pad=({dw:.1f}, {dh:.1f}), max_err={max_err:.6f}")
    print(f"[L1-02] 저장 경로: {out_path}")

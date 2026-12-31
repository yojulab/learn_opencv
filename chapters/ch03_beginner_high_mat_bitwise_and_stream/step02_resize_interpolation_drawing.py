"""step02: 최근접(INTER_NEAREST) vs 양선형(INTER_LINEAR) 보간법 비교 및 도형·텍스트 주석 드로잉.

[학습 목표]
- 이미지를 1/4 해상도로 축소한 뒤 다시 원 크기로 확대할 때 발생하는 보간 오차를 정량(MAE)으로 비교합니다.
- 최근접 보간($f(x, y) = f(\\mathrm{round}(x), \\mathrm{round}(y))$)과 양선형 보간(인접 4화소 가중 평균)의 계단 현상 차이를 이해합니다.
- 사각형, 원, 직선, 텍스트 오버레이 드로잉으로 관심영역(ROI)을 시각화하는 기본 API를 익힙니다.

[01_beginner.py / 02_expert.py 연결점]
- `02_expert.py`의 `_resize_rgb` 보간 MAE 계산과 `_draw_annotations` 도형·텍스트 오버레이를 단독 실행 가능한 스텝으로 분리했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def _resize_image(img: np.ndarray, size_hw: tuple[int, int], nearest: bool = False) -> np.ndarray:
    """OpenCV(또는 Pillow 폴백)로 이미지를 지정한 (높이, 너비)로 리사이즈합니다."""
    cv2 = get_cv2()
    h, w = size_hw
    if cv2 is not None:
        interp = cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR
        return cv2.resize(img, (w, h), interpolation=interp)
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.BILINEAR
    return np.asarray(Image.fromarray(img).resize((w, h), resample), dtype=np.uint8)


def _draw_roi_annotations(img_rgb: np.ndarray) -> np.ndarray:
    """이미지에 중앙 사각형, 중심 원, 수평 중심선, ROI 라벨 텍스트를 그립니다."""
    canvas = img_rgb.copy()
    cv2 = get_cv2()
    h, w = canvas.shape[:2]
    if cv2 is not None:
        cv2.rectangle(canvas, (w // 4, h // 4), (3 * w // 4, 3 * h // 4), (40, 220, 120), 2)
        cv2.circle(canvas, (w // 2, h // 2), 26, (255, 190, 40), 2)
        cv2.line(canvas, (0, h // 2), (w - 1, h // 2), (100, 180, 255), 1)
        cv2.putText(canvas, "ROI Mat", (w // 4 + 4, h // 4 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 220, 120), 1)
        return canvas

    pil = Image.fromarray(canvas)
    draw = ImageDraw.Draw(pil)
    draw.rectangle([w // 4, h // 4, 3 * w // 4, 3 * h // 4], outline=(40, 220, 120), width=2)
    draw.ellipse([w // 2 - 26, h // 2 - 26, w // 2 + 26, h // 2 + 26], outline=(255, 190, 40), width=2)
    draw.line([(0, h // 2), (w - 1, h // 2)], fill=(100, 180, 255), width=1)
    draw.text((w // 4 + 4, max(0, h // 4 - 14)), "ROI Mat", fill=(40, 220, 120))
    return np.asarray(pil, dtype=np.uint8)


def run_step(target_size: int = 256) -> dict:
    """보간법(INTER_NEAREST vs INTER_LINEAR) 오차 비교와 도형·텍스트 주석 드로잉을 수행합니다."""
    seed_everything(42)
    with measure_latency("ch00_step02_resize_interpolation_drawing") as timer:
        # [1단계] 원본 로드 및 기준 해상도(256x256) 정규화
        lena = load_sample_image("lena.png")
        base = _resize_image(lena, (target_size, target_size), nearest=False)

        # [2단계] 1/4 해상도(64x64)로 다운샘플링 후 최근접 / 양선형 보간으로 각각 업샘플링
        down_size = target_size // 4
        tiny = _resize_image(base, (down_size, down_size), nearest=True)
        nn_up = _resize_image(tiny, (target_size, target_size), nearest=True)
        lin_up = _resize_image(tiny, (target_size, target_size), nearest=False)

        # [3단계] 기준 이미지 대비 MAE 및 두 보간 결과 간 차이(MAE) 계산
        nn_vs_base_mae = float(np.mean(np.abs(nn_up.astype(np.float32) - base.astype(np.float32))))
        lin_vs_base_mae = float(np.mean(np.abs(lin_up.astype(np.float32) - base.astype(np.float32))))
        nn_vs_lin_mae = float(np.mean(np.abs(nn_up.astype(np.float32) - lin_up.astype(np.float32))))

        # [4단계] 사각형·원·직선·텍스트 주석 오버레이 및 변경된 픽셀 수 집계
        annotated = _draw_roi_annotations(base)
        changed_pixels = int(np.any(annotated != base, axis=-1).sum())

        # [5단계] 보간법 비교 및 ROI 주석 결과 멀티패널 시각화 저장
        out_path = plot_and_show_panels(
            [
                {"title": "Base", "image": base},
                {"title": "INTER_NEAREST (4x)", "image": nn_up},
                {"title": "INTER_LINEAR (4x)", "image": lin_up},
                {"title": "ROI Annotated", "image": annotated},
                {
                    "title": "Interp MAE",
                    "y": [round(nn_vs_base_mae, 3), round(lin_vs_base_mae, 3), round(nn_vs_lin_mae, 3)],
                    "x": ["NN-Base", "Lin-Base", "NN-Lin"],
                    "kind": "bar",
                },
            ],
            "ch03_step02_resize_draw.png",
            suptitle="Ch03 Step02: Interpolation & ROI Drawing",
        )

    return {
        "step": "step02",
        "feature": "resize_interpolation_drawing",
        "backend": backend_name(),
        "target_size": int(target_size),
        "downsampled_size": int(down_size),
        "nearest_vs_base_mae": round(nn_vs_base_mae, 3),
        "linear_vs_base_mae": round(lin_vs_base_mae, 3),
        "nearest_vs_linear_mae": round(nn_vs_lin_mae, 3),
        "annotated_changed_pixels": changed_pixels,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch00 step02: Resize Interpolation & Drawing", run_step())

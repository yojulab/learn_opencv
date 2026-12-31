"""step03: 배경 밝기 자동 판별 이진 마스크 생성과 Bitwise 로고 무손실 합성.

[학습 목표]
- 로고 이미지 좌상단 코너(`logo_gray[0, 0]`) 밝기를 판별해 어두운 배경/밝은 배경에 맞는 전경 이진 마스크를 자동 생성합니다.
- `bitwise_not`으로 배경 보존용 역마스크(`mask_inv`)를 만들고, `bitwise_and`로 배경 ROI와 로고 전경을 각각 추출한 뒤 더합니다.
- $\\mathrm{Out} = (\\mathrm{ROI} \\land \\neg M) + (\\mathrm{Logo} \\land M)$ 수식으로 반투명 번짐 없이 무손실 합성이 이뤄짐을 확인합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 기본 bitwise 연산과 `02_expert.py`의 `_overlay_logo_bitwise` 로직을 결합한 독립 실습입니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def _resize_rgb(img: np.ndarray, size_hw: tuple[int, int]) -> np.ndarray:
    cv2 = get_cv2()
    h, w = size_hw
    if cv2 is not None:
        return cv2.resize(img, (w, h), interpolation=cv2.INTER_LINEAR)
    return np.asarray(Image.fromarray(img).resize((w, h), Image.Resampling.BILINEAR), dtype=np.uint8)


def run_step(target_size: int = 256, logo_size: int = 64) -> dict:
    """opencv_logo.png의 배경 밝기 자동 판별 마스크를 생성해 lena.png에 무손실 Bitwise 합성합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch00_step03_bitwise_mask_compositing") as timer:
        # [1단계] 배경 이미지(lena.png)와 로고 이미지(opencv_logo.png) 로드 및 크기 정렬
        lena = _resize_rgb(load_sample_image("lena.png"), (target_size, target_size))
        logo_rs = _resize_rgb(load_sample_image("opencv_logo.png"), (logo_size, logo_size))

        # 합성 위치: 좌상단 (10, 10) ~ (10 + logo_size, 10 + logo_size)
        y0, x0 = 10, 10
        out = lena.copy()
        roi = out[y0 : y0 + logo_size, x0 : x0 + logo_size].copy()

        # [2단계] 코너 픽셀 밝기로 어두운 배경/밝은 배경 자동 판별 후 전경 이진 마스크 생성
        if cv2 is not None:
            logo_gray = cv2.cvtColor(logo_rs, cv2.COLOR_RGB2GRAY)
            dark_bg = float(logo_gray[0, 0]) < 128.0
            if dark_bg:
                _, mask = cv2.threshold(logo_gray, 20, 255, cv2.THRESH_BINARY)
            else:
                _, mask = cv2.threshold(logo_gray, 240, 255, cv2.THRESH_BINARY_INV)
            mask_inv = cv2.bitwise_not(mask)

            # [3단계] bitwise_and로 배경 영역과 로고 전경 영역을 분리 후 가산 합성
            bg_part = cv2.bitwise_and(roi, roi, mask=mask_inv)
            fg_part = cv2.bitwise_and(logo_rs, logo_rs, mask=mask)
            blended_roi = cv2.add(bg_part, fg_part)
        else:
            logo_gray = logo_rs.mean(axis=2)
            dark_bg = float(logo_gray[0, 0]) < 128.0
            mask_bool = (logo_gray > 20.0) if dark_bg else (logo_gray < 240.0)
            mask = (mask_bool.astype(np.uint8)) * 255
            mask_inv = np.bitwise_not(mask)

            mask_3d = mask_bool[..., None]
            bg_part = np.where(~mask_3d, roi, 0)
            fg_part = np.where(mask_3d, logo_rs, 0)
            blended_roi = (bg_part + fg_part).astype(np.uint8)

        out[y0 : y0 + logo_size, x0 : x0 + logo_size] = blended_roi

        # [4단계] 마스크 픽셀 비율 및 비마스크 영역(배경) 무손실 보존 오차 검증
        fg_mask_bool = mask > 0
        bg_preservation_max_diff = int(
            np.max(np.abs(blended_roi[~fg_mask_bool].astype(np.int16) - roi[~fg_mask_bool].astype(np.int16)))
        )
        fg_exact_match_ratio = float(np.mean(blended_roi[fg_mask_bool] == logo_rs[fg_mask_bool]))

        # [5단계] 마스크·역마스크·추출 전경/배경·최종 합성 결과 시각화 저장
        out_path = plot_and_show_panels(
            [
                {"title": "FG Binary Mask", "image": mask},
                {"title": "BG Inverse Mask", "image": mask_inv},
                {"title": "BG Extracted", "image": bg_part},
                {"title": "FG Extracted", "image": fg_part},
                {"title": "Lossless Composite", "image": out},
            ],
            "ch03_step03_bitwise_mask.png",
            suptitle="Ch03 Step03: Bitwise Mask Compositing",
        )

    return {
        "step": "step03",
        "feature": "bitwise_mask_compositing",
        "backend": backend_name(),
        "logo_size": int(logo_size),
        "detected_dark_background": bool(dark_bg),
        "fg_mask_pixels": int(fg_mask_bool.sum()),
        "bg_mask_pixels": int((mask_inv > 0).sum()),
        "mask_coverage_ratio": round(float(fg_mask_bool.mean()), 4),
        "bg_preservation_max_diff": bg_preservation_max_diff,
        "fg_exact_match_ratio": round(fg_exact_match_ratio, 4),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch00 step03: Bitwise Mask Compositing", run_step())

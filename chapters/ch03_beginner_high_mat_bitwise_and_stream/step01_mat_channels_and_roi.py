"""step01: OpenCV Mat 메모리 구조, RGB↔BGR 채널 순서 차이, 중앙 ROI 슬라이싱 검증.

[학습 목표]
- OpenCV/NumPy 이미지 배열(Mat)의 `shape`, `dtype`, `strides`, `nbytes`, C-연속성(`C_CONTIGUOUS`)을 확인합니다.
- Pillow/matplotlib의 RGB 순서와 OpenCV 기본 BGR 순서의 채널 인덱스 차이를 수치로 검증합니다.
- 이미지 중앙 50% 관심영역(ROI)을 슬라이싱하고, 뷰(view)와 복사본(`.copy()`)의 메모리 공유 차이를 이해합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 `lena.png` 로드, ROI 크롭, RGB/BGR 채널 평균 비교 파트를 독립 단계로 분리한 실습입니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_sample_image


def run_step() -> dict:
    """lena.png의 Mat 메모리 구조, RGB↔BGR 채널 순서 및 중앙 ROI 슬라이싱을 검증합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch00_step01_mat_channels_and_roi") as timer:
        # [1단계] 샘플 이미지(lena.png) 로드 및 ndarray/Mat 메모리 메타데이터 점검
        lena_rgb = load_sample_image("lena.png", as_bgr=False)
        h, w, c = lena_rgb.shape
        is_c_contiguous = bool(lena_rgb.flags["C_CONTIGUOUS"])
        strides = tuple(int(s) for s in lena_rgb.strides)
        nbytes = int(lena_rgb.nbytes)

        # [2단계] RGB ↔ BGR 채널 순서 변환 및 0번 채널(R vs B) 평균 비교
        if cv2 is not None:
            lena_bgr = cv2.cvtColor(lena_rgb, cv2.COLOR_RGB2BGR)
            restored_rgb = cv2.cvtColor(lena_bgr, cv2.COLOR_BGR2RGB)
        else:
            # OpenCV 미설치 시 마지막 축 역순([..., ::-1])으로 RGB↔BGR 채널 스왑
            lena_bgr = lena_rgb[..., ::-1].copy()
            restored_rgb = lena_bgr[..., ::-1].copy()

        rgb_ch0_mean = float(lena_rgb[..., 0].mean())  # Red 채널 평균
        bgr_ch0_mean = float(lena_bgr[..., 0].mean())  # Blue 채널 평균
        roundtrip_max_diff = int(np.max(np.abs(lena_rgb.astype(np.int16) - restored_rgb.astype(np.int16))))

        # [3단계] 중앙 50% 관심영역(ROI: y ∈ [h/4, 3h/4), x ∈ [w/4, 3w/4)) 슬라이싱
        y1, y2 = h // 4, (3 * h) // 4
        x1, x2 = w // 4, (3 * w) // 4
        roi_view = lena_rgb[y1:y2, x1:x2]
        roi_copy = roi_view.copy()

        # 슬라이싱 뷰는 원본 메모리를 공유하고(.shares_memory == True), .copy()는 독립 버퍼를 할당함
        view_shares_memory = bool(np.shares_memory(lena_rgb, roi_view))
        copy_shares_memory = bool(np.shares_memory(lena_rgb, roi_copy))
        roi_mean_rgb = [round(float(roi_copy[..., idx].mean()), 2) for idx in range(c)]

        # [4단계] RGB/BGR 채널 순서 및 중앙 ROI 비교 멀티패널 시각화 저장
        out_path = plot_and_show_panels(
            [
                {"title": "RGB Original", "image": lena_rgb},
                {"title": "BGR Swapped (Ch0=B)", "image": lena_bgr},
                {"title": "Center ROI (50%)", "image": roi_copy},
                {"title": "ROI RGB Mean", "y": roi_mean_rgb, "x": ["R", "G", "B"], "kind": "bar"},
            ],
            "ch03_step01_mat_roi.png",
            suptitle="Ch03 Step01: Mat Channels & Center ROI",
        )

    return {
        "step": "step01",
        "feature": "mat_channels_and_roi",
        "backend": backend_name(),
        "shape": [int(h), int(w), int(c)],
        "dtype": str(lena_rgb.dtype),
        "strides": list(strides),
        "nbytes": nbytes,
        "c_contiguous": is_c_contiguous,
        "rgb_ch0_mean": round(rgb_ch0_mean, 2),
        "bgr_ch0_mean": round(bgr_ch0_mean, 2),
        "roundtrip_max_diff": roundtrip_max_diff,
        "roi_shape": [int(v) for v in roi_copy.shape],
        "roi_shares_memory_view": view_shares_memory,
        "roi_shares_memory_copy": copy_shares_memory,
        "roi_mean_rgb": roi_mean_rgb,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch00 step01: Mat Channels & ROI", run_step())

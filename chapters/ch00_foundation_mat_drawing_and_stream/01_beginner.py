"""ch00 Beginner: OpenCV Mat 채널·ROI 크롭·Bitwise 마스크 합성·비디오 스트림 속성."""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import backend_name, get_cv2
from shared.env_config import print_report, seed_everything
from shared.lecture_data import inspect_video_stream, load_sample_image


def run_beginner() -> dict:
    seed_everything(42)
    cv2 = get_cv2()

    # 1. 실제 샘플 이미지 로드 (data/images/lena.png, opencv_logo.png)
    lena_rgb = load_sample_image("lena.png")
    logo_rgb = load_sample_image("opencv_logo.png")

    # 2. ROI 크롭 & 채널 통계 (RGB -> BGR 순서 차이 확인)
    h, w = lena_rgb.shape[:2]
    roi = lena_rgb[h // 4 : (3 * h) // 4, w // 4 : (3 * w) // 4]
    lena_bgr = lena_rgb[..., ::-1]
    r_mean, b_mean = float(lena_rgb[..., 0].mean()), float(lena_bgr[..., 0].mean())

    # 3. Bitwise 논리 연산 마스크 기초 (기존 etc/legacy_scripts/basic/07.bitwise_op.py)
    canvas_a = np.zeros((200, 200), dtype=np.uint8)
    canvas_b = np.zeros((200, 200), dtype=np.uint8)
    yy, xx = np.mgrid[0:200, 0:200]
    canvas_a[(yy - 100) ** 2 + (xx - 100) ** 2 <= 64**2] = 255
    canvas_b[:, :100] = 255

    if cv2 is not None:
        b_and = cv2.bitwise_and(canvas_a, canvas_b)
        b_or = cv2.bitwise_or(canvas_a, canvas_b)
        b_xor = cv2.bitwise_xor(canvas_a, canvas_b)
    else:
        b_and = np.bitwise_and(canvas_a, canvas_b)
        b_or = np.bitwise_or(canvas_a, canvas_b)
        b_xor = np.bitwise_xor(canvas_a, canvas_b)

    # 4. 비디오 스트림 속성 읽기 (기존 basic/20.read_video_file.py & processing/11)
    stream = inspect_video_stream("roadway_01.mp4", sample_count=2)

    return {
        "mode": "beginner",
        "backend": backend_name(),
        "lena_shape": list(lena_rgb.shape),
        "logo_shape": list(logo_rgb.shape),
        "roi_shape": list(roi.shape),
        "rgb_ch0_mean_vs_bgr_ch0_mean": [round(r_mean, 2), round(b_mean, 2)],
        "bitwise_pixels": {
            "and": int((b_and > 0).sum()),
            "or": int((b_or > 0).sum()),
            "xor": int((b_xor > 0).sum()),
        },
        "video_stream": {
            "path": stream["path"],
            "fps": stream["fps"],
            "frame_count": stream["frame_count"],
            "resolution": [stream["width"], stream["height"]],
            "sampled_frames": len(stream["frames_rgb"]),
        },
    }


if __name__ == "__main__":
    print_report("ch00 Beginner", run_beginner())

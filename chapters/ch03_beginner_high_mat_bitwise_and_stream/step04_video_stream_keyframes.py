"""step04: 비디오 스트림(roadway_01.mp4) 메타데이터 추출 및 대표 키프레임 밝기 통계 분석.

[학습 목표]
- `inspect_video_stream` (`cv2.VideoCapture` 또는 오프라인 시퀀스 폴백)을 통해 비디오 파일의 FPS, 해상도, 총 프레임 수를 조회합니다.
- 균일 간격으로 추출한 대표 키프레임(Keyframe)들의 평균 휘도(Luma)와 표준편차를 계산해 조명 변동 여부를 점검합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 `video_stream` 속성 조회와 `02_expert.py`의 대표 키프레임 추출 기능을 독립 스텝으로 정리했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import backend_name, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import inspect_video_stream


def run_step(video_name: str = "roadway_01.mp4", sample_count: int = 3) -> dict:
    """roadway_01.mp4 스트림 속성을 추출하고 대표 키프레임의 밝기 통계를 계산합니다."""
    seed_everything(42)

    with measure_latency("ch00_step04_video_stream_keyframes") as timer:
        # [1단계] 비디오 스트림 오픈 및 메타데이터·키프레임 추출
        stream = inspect_video_stream(video_name, sample_count=sample_count)
        frames_rgb = stream["frames_rgb"]

        # [2단계] 추출된 키프레임별 휘도(ITU-R BT.601 근사: 0.299R + 0.587G + 0.114B) 통계 계산
        keyframe_stats: list[dict] = []
        weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
        for idx, frame in enumerate(frames_rgb):
            luma = np.tensordot(frame.astype(np.float32), weights, axes=([-1], [0]))
            keyframe_stats.append(
                {
                    "keyframe_idx": idx,
                    "shape": [int(v) for v in frame.shape],
                    "mean_luma": round(float(luma.mean()), 2),
                    "std_luma": round(float(luma.std()), 2),
                    "min_val": int(frame.min()),
                    "max_val": int(frame.max()),
                }
            )

        mean_luma_overall = float(np.mean([s["mean_luma"] for s in keyframe_stats]))
        duration_sec = (
            round(float(stream["frame_count"]) / float(stream["fps"]), 2)
            if float(stream["fps"]) > 0.0
            else 0.0
        )

        # [3단계] 추출된 대표 키프레임과 프레임별 평균 휘도 차트 시각화 저장
        panels = [{"title": f"Keyframe {idx}", "image": frame} for idx, frame in enumerate(frames_rgb)]
        panels.append(
            {
                "title": "Keyframe Mean Luma",
                "y": [s["mean_luma"] for s in keyframe_stats],
                "x": [f"KF{s['keyframe_idx']}" for s in keyframe_stats],
                "kind": "bar",
            }
        )
        out_path = plot_and_show_panels(
            panels,
            "ch03_step04_video_keyframes.png",
            suptitle="Ch03 Step04: Video Stream Keyframes & Luma",
        )

    return {
        "step": "step04",
        "feature": "video_stream_keyframes",
        "backend": backend_name(),
        "stream_backend": stream["backend"],
        "video_path": stream["path"],
        "size_bytes": int(stream["size_bytes"]),
        "fps": float(stream["fps"]),
        "frame_count": int(stream["frame_count"]),
        "resolution": [int(stream["width"]), int(stream["height"])],
        "estimated_duration_sec": duration_sec,
        "sampled_keyframes": len(frames_rgb),
        "mean_luma_overall": round(mean_luma_overall, 2),
        "keyframe_stats": keyframe_stats,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch00 step04: Video Stream & Keyframes", run_step())

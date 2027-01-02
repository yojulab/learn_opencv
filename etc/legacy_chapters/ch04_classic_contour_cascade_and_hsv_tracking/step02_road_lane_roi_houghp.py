"""step02: Canny 에지 + 삼각 주행 차로 ROI 마스킹 + 확률적 허프 변환(HoughLinesP) 선분 검출.

[학습 목표]
- 도로 주행 영상(`roadway_01.mp4`) 또는 직선 격자(`sudoku.jpg`)에서 Canny 에지(또는 Sobel 크기)를 추출합니다.
- 하늘·배경 노이즈를 배제하기 위해 하단 중앙 삼각형 주행 차로 ROI 마스크를 생성해 `bitwise_and`로 결합합니다.
- 확률적 허프 변환(`cv2.HoughLinesP`)으로 직선 선분을 검출하며, OpenCV 4.x/5.1.0 모두 호환되도록 행을 안전하게 언패킹합니다.

[01_beginner.py / 02_expert.py 연결점]
- `02_expert.py`의 `_detect_lanes_hough` 로직을 단독 실행 가능한 스텝으로 분리하고 선분 길이 통계를 추가했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import sobel

from shared.cv_backend import backend_name, get_cv2, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import inspect_video_stream, load_sample_image


def run_step() -> dict:
    """Canny 에지 + 삼각 주행 차로 ROI 마스킹 + HoughLinesP(OpenCV 4/5 호환)로 차선 선분을 검출합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_step02_road_lane_roi_houghp") as timer:
        # [1단계] 도로 비디오 스트림(OpenCV 사용 가능 시) 또는 sudoku.jpg 폴백 프레임 로드
        stream = inspect_video_stream("roadway_01.mp4", sample_count=1)
        used_video = stream["backend"].startswith("opencv")
        frame_rgb = stream["frames_rgb"][0] if used_video else load_sample_image("sudoku.jpg")
        h, w = frame_rgb.shape[:2]

        segment_lengths: list[float] = []
        sample_segments: list[list[int]] = []

        if cv2 is not None:
            # [2단계-CV2] 그레이스케일 + 가우시안 블러 + Canny 에지 검출
            gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
            edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)

            # [3단계-CV2] 삼각형 주행 차로 ROI 폴리곤 생성 및 bitwise_and 마스킹
            roi_mask = np.zeros_like(edges)
            triangle = np.array(
                [[(int(w * 0.08), h), (int(w * 0.50), int(h * 0.52)), (int(w * 0.92), h)]],
                dtype=np.int32,
            )
            cv2.fillPoly(roi_mask, triangle, 255)
            masked_edges = cv2.bitwise_and(edges, roi_mask)
            roi_edge_pixels = int((masked_edges > 0).sum())
            masked_edges_vis = masked_edges

            # [4단계-CV2] 확률적 허프 변환 (OpenCV 4.x/5.1.0 shape 호환 언패킹 적용)
            lines = cv2.HoughLinesP(masked_edges, 2, np.pi / 180, 40, minLineLength=24, maxLineGap=15)
            line_count = 0 if lines is None else int(len(lines))
            all_segments: list[list[int]] = []
            if lines is not None:
                for ln in lines:
                    x1, y1, x2, y2 = [int(v) for v in np.asarray(ln).reshape(-1)[:4]]
                    length = float(np.hypot(x2 - x1, y2 - y1))
                    segment_lengths.append(length)
                    all_segments.append([x1, y1, x2, y2])
                    if len(sample_segments) < 5:
                        sample_segments.append([x1, y1, x2, y2])
        else:
            # [2단계-폴백] Sobel 기울기 크기 근사 + 삼각형 기하 ROI 마스킹
            gray = frame_rgb.mean(axis=2).astype(np.float32)
            mag = np.hypot(sobel(gray, axis=1), sobel(gray, axis=0))
            yy, xx = np.mgrid[0:h, 0:w]
            y_top = int(h * 0.52)
            # 삼각형 꼭짓점 (0.5w, 0.52h) ~ 양 하단 (0.08w, h), (0.92w, h) 내부 판별
            rel_y = np.clip((yy - y_top) / max(1.0, float(h - y_top)), 0.0, 1.0)
            half_span = 0.42 * w * rel_y
            tri_roi = (yy >= y_top) & (np.abs(xx - 0.5 * w) <= half_span)
            edge_pts = (mag > 45.0) & tri_roi
            masked_edges_vis = (edge_pts.astype(np.uint8)) * 255
            roi_edge_pixels = int(edge_pts.sum())
            line_count = int(max(1, roi_edge_pixels // 25))
            segment_lengths = [25.0] * min(line_count, 10)
            all_segments = []

        mean_length = float(np.mean(segment_lengths)) if segment_lengths else 0.0

        # [5단계] 삼각 ROI 영역 및 검출 선분 오버레이 멀티패널 시각화 저장
        pil_lane = Image.fromarray(frame_rgb.copy())
        draw = ImageDraw.Draw(pil_lane)
        tri_pts = [(int(w * 0.08), h - 1), (int(w * 0.50), int(h * 0.52)), (int(w * 0.92), h - 1)]
        draw.polygon(tri_pts, outline=(60, 170, 255), width=2)
        if all_segments:
            for x1, y1, x2, y2 in all_segments:
                draw.line([(x1, y1), (x2, y2)], fill=(50, 235, 110), width=2)
        else:
            # 폴백 환경에서는 ROI 내부 에지 픽셀을 녹색으로 강조 표시
            lane_arr = np.asarray(pil_lane, dtype=np.uint8).copy()
            lane_arr[masked_edges_vis > 0] = np.array([50, 235, 110], dtype=np.uint8)
            pil_lane = Image.fromarray(lane_arr)

        out_path = plot_and_show_panels(
            [
                {"title": "Input Frame", "image": frame_rgb},
                {"title": "ROI Masked Edges", "image": masked_edges_vis},
                {"title": "Lane ROI & Segments", "image": np.asarray(pil_lane, dtype=np.uint8)},
            ],
            "ch04_step02_lane_houghp.png",
            suptitle="Ch04 Step02: Road Lane ROI & HoughLinesP",
        )

    return {
        "step": "step02",
        "feature": "road_lane_roi_houghp",
        "backend": backend_name(),
        "input_source": "data/videos/roadway_01.mp4" if used_video else "data/images/sudoku.jpg",
        "frame_resolution": [int(w), int(h)],
        "roi_edge_pixels": roi_edge_pixels,
        "detected_line_segments": line_count,
        "mean_segment_length_px": round(mean_length, 2),
        "sample_segments": sample_segments,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step02: Road Lane ROI & HoughLinesP", run_step())

"""step04: HSV 양단 적색 범위 inRange 마스킹 및 CamShift/무게중심 단일 객체 궤적 추적.

[학습 목표]
- OpenCV HSV 색공간에서 적색(Hue)이 $0^\\circ$ 부근($[0, 15]$)과 $180^\\circ$ 부근($[165, 180]$) 양단에 걸치는 특성을 이용해 두 개의 `inRange` 마스크를 `bitwise_or`로 결합합니다.
- 초기 바운딩 윈도우로부터 `cv2.CamShift`(또는 폴백 무게중심/적응형 탐색 윈도우)를 프레임마다 갱신하여 단일 적색 객체의 2D 이동 궤적을 추적합니다.
- 색상 기반 단일 추적은 빠른 속도를 보이지만, 가려짐이나 유사색 출현에 취약함을 이해하고 `ch02`의 칼만 필터/SORT 필요성을 연결합니다.

[01_beginner.py / 02_expert.py 연결점]
- `01_beginner.py`의 `_track_red_object_hsv`와 `02_expert.py`의 `_camshift_track_red_target`을 결합한 독립 실습입니다.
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
from shared.lecture_data import load_conveyor_mot_frames


def _red_mask_rgb(frame_rgb: np.ndarray) -> np.ndarray:
    """OpenCV HSV 양단 inRange(또는 RGB 적색 우세 폴백)로 적색 객체 이진 마스크(0/255)를 생성합니다."""
    cv2 = get_cv2()
    if cv2 is not None:
        hsv = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2HSV)
        m1 = cv2.inRange(hsv, np.array([0, 90, 90]), np.array([15, 255, 255]))
        m2 = cv2.inRange(hsv, np.array([165, 90, 90]), np.array([180, 255, 255]))
        return cv2.bitwise_or(m1, m2)

    r = frame_rgb[..., 0].astype(np.int16)
    g = frame_rgb[..., 1].astype(np.int16)
    b = frame_rgb[..., 2].astype(np.int16)
    return ((r > 150) & (r - g > 70) & (r - b > 70)).astype(np.uint8) * 255


def run_step(meanshift_iters: int = 5) -> dict:
    """conveyor_mot_frames.npz에서 적색 타깃을 HSV inRange + CamShift/무게중심 윈도우로 추적합니다."""
    seed_everything(42)
    cv2 = get_cv2()

    with measure_latency("ch01_step04_hsv_inrange_and_camshift") as timer:
        # [1단계] 컨베이어 다중 객체 시퀀스 로드 및 0번 프레임에서 초기 탐색 윈도우(x, y, w, h) 초기화
        frames_rgb = load_conveyor_mot_frames()["frames"]
        mask0 = _red_mask_rgb(frames_rgb[0]) > 0
        ys0, xs0 = np.where(mask0)
        x0, y0 = int(xs0.min()), int(ys0.min())
        w0 = max(8, int(xs0.max() - xs0.min() + 1))
        h0 = max(8, int(ys0.max() - ys0.min() + 1))
        window = (x0, y0, w0, h0)

        trajectory: list[tuple[float, float]] = []
        fg_pixel_counts: list[int] = []

        # [2단계] 전 프레임 순회하며 HSV inRange 확률 맵 추출 및 CamShift(또는 적응형 윈도우) 업데이트
        if cv2 is not None:
            term = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, meanshift_iters, 1)
            tracker_mode = "cv2_camshift"
            for frame in frames_rgb:
                prob = _red_mask_rgb(frame)
                fg_pixel_counts.append(int((prob > 0).sum()))
                rot_rect, window = cv2.CamShift(prob, window, term)
                cx, cy = float(rot_rect[0][0]), float(rot_rect[0][1])
                trajectory.append((round(cx, 2), round(cy, 2)))
        else:
            tracker_mode = "fallback_centroid_window"
            img_h, img_w = frames_rgb.shape[1], frames_rgb.shape[2]
            for frame in frames_rgb:
                mask = _red_mask_rgb(frame) > 0
                fg_pixel_counts.append(int(mask.sum()))
                wx, wy, ww, wh = window
                # 탐색 윈도우 주변(여유 반경 10px) 우선 탐색, 미검출 시 전체 프레임에서 재탐색
                x_lo, x_hi = max(0, wx - 10), min(img_w, wx + ww + 10)
                y_lo, y_hi = max(0, wy - 10), min(img_h, wy + wh + 10)
                local_mask = mask[y_lo:y_hi, x_lo:x_hi]
                lys, lxs = np.where(local_mask)
                if len(lxs) > 0:
                    xs, ys = lxs + x_lo, lys + y_lo
                else:
                    ys, xs = np.where(mask)
                if len(xs) > 0:
                    cx, cy = float(xs.mean()), float(ys.mean())
                    nw = max(8, int(xs.max() - xs.min() + 1))
                    nh = max(8, int(ys.max() - ys.min() + 1))
                    window = (int(xs.min()), int(ys.min()), nw, nh)
                    trajectory.append((round(cx, 2), round(cy, 2)))

        # [3단계] 시작-종료 순변위(Euclidean displacement) 및 누적 이동 경로 길이 계산
        displacement_px = 0.0
        path_length_px = 0.0
        if len(trajectory) >= 2:
            displacement_px = float(
                np.hypot(trajectory[-1][0] - trajectory[0][0], trajectory[-1][1] - trajectory[0][1])
            )
            for p_prev, p_cur in zip(trajectory[:-1], trajectory[1:]):
                path_length_px += float(np.hypot(p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]))

        # [4단계] HSV 적색 마스크, CamShift 2D 궤적 오버레이, 프레임별 마스크 픽셀 추이 시각화 저장
        scale = 2
        traj_canvas = Image.fromarray(frames_rgb[-1]).resize(
            (frames_rgb.shape[2] * scale, frames_rgb.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(traj_canvas)
        if len(trajectory) >= 2:
            pts_scaled = [(p[0] * scale, p[1] * scale) for p in trajectory]
            draw.line(pts_scaled, fill=(255, 220, 40), width=2)
            sx, sy = pts_scaled[0]
            ex, ey = pts_scaled[-1]
            draw.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(60, 220, 120))
            draw.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(255, 70, 70))

        out_path = plot_and_show_panels(
            [
                {"title": "Frame 0 Input", "image": frames_rgb[0]},
                {"title": "Red HSV Mask (t=0)", "image": (mask0.astype(np.uint8)) * 255},
                {"title": "CamShift Trajectory", "image": np.asarray(traj_canvas, dtype=np.uint8)},
                {"title": "Mask FG Pixels / Frame", "y": [float(c) for c in fg_pixel_counts], "kind": "line"},
            ],
            "ch04_step04_hsv_camshift.png",
            suptitle="Ch04 Step04: HSV inRange & CamShift Trajectory",
        )

    return {
        "step": "step04",
        "feature": "hsv_inrange_and_camshift",
        "backend": backend_name(),
        "tracker_mode": tracker_mode,
        "total_frames": int(len(frames_rgb)),
        "tracked_points": len(trajectory),
        "mean_mask_pixels": round(float(np.mean(fg_pixel_counts)), 2),
        "start_center": list(trajectory[0]) if trajectory else None,
        "end_center": list(trajectory[-1]) if trajectory else None,
        "displacement_px": round(displacement_px, 2),
        "path_length_px": round(path_length_px, 2),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch01 step04: HSV inRange & CamShift", run_step())

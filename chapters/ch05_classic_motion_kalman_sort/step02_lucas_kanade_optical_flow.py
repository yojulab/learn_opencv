"""step02: Lucas-Kanade 광학 흐름(Optical Flow) 공간·시간 미분 정규방정식 풀이.

[학습 목표]
- 휘도 불변 가정(Brightness Constancy): $I(x+u, y+v, t+1) \\approx I(x, y, t)$의 1차 테일러 전개식 $I_x u + I_y v + I_t = 0$을 이해합니다.
- 단일 픽셀에서 식이 1개, 미지수가 2개($u, v$)인 구멍 문제(Aperture Problem)를 해결하기 위해 윈도우 영역에 대해 최소자승 정규방정식을 세웁니다:
  $$\\begin{bmatrix} \\sum I_x^2 & \\sum I_x I_y \\\\ \\sum I_x I_y & \\sum I_y^2 \\end{bmatrix} \\begin{bmatrix} u \\\\ v \\end{bmatrix} = -\\begin{bmatrix} \\sum I_x I_t \\\\ \\sum I_y I_t \\end{bmatrix}$$
- `conveyor_mot_frames.npz` 연속 프레임에서 카메라 패닝/지터 변위(`dx, dy`)를 추정하고 피크 프레임(`t=10, 21`)을 탐지합니다.

[01_beginner.py / 02_expert.py 연결점]
- `02_expert.py`의 `lucas_kanade_shift` 함수를 독립 스크립트로 분리하고 카메라 패닝 피크 프레임 분석을 추가했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw

from shared.cv_backend import backend_name, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames


def lucas_kanade_shift(prev: np.ndarray, curr: np.ndarray, reg: float = 1e-2) -> tuple[float, float]:
    """연속 그레이스케일 프레임 간 공간 미분(Ix, Iy)과 시간 차분(It)으로 변위(dx, dy)를 추정합니다."""
    # [1단계] 중앙 차분(Central Difference)으로 공간 기울기 Ix, Iy 및 전진 차분으로 시간 변화량 It 계산
    ix = np.zeros_like(prev, dtype=np.float64)
    iy = np.zeros_like(prev, dtype=np.float64)
    ix[:, 1:-1] = (prev[:, 2:] - prev[:, :-2]) * 0.5
    iy[1:-1, :] = (prev[2:, :] - prev[:-2, :]) * 0.5
    it = curr.astype(np.float64) - prev.astype(np.float64)

    # [2단계] 구조 텐서(Structure Tensor) A = [[ΣIx², ΣIxIy], [ΣIxIy, ΣIy²]] + λI 및 우변 벡터 b 구성
    a11 = float(np.sum(ix * ix)) + reg
    a22 = float(np.sum(iy * iy)) + reg
    a12 = float(np.sum(ix * iy))
    b1 = -float(np.sum(ix * it))
    b2 = -float(np.sum(iy * it))

    mat = np.array([[a11, a12], [a12, a22]], dtype=np.float64)
    vec = np.array([b1, b2], dtype=np.float64)
    try:
        dx, dy = np.linalg.solve(mat, vec)
        return float(dx), float(dy)
    except np.linalg.LinAlgError:
        return 0.0, 0.0


def run_step(reg: float = 1e-2) -> dict:
    """conveyor_mot_frames.npz 전 프레임 쌍에 대해 Lucas-Kanade 광학 흐름 변위를 추정합니다."""
    seed_everything(42)

    with measure_latency("ch02_step02_lucas_kanade_optical_flow") as timer:
        seq = load_conveyor_mot_frames()
        frames_gray = seq["frames"].mean(axis=-1).astype(np.float32)
        num_frames = int(frames_gray.shape[0])

        shifts: list[dict] = []
        magnitudes: list[float] = []

        # [3단계] t=1..T-1 연속 프레임 쌍 (frame[t-1], frame[t]) 광학 흐름 추정
        for t in range(1, num_frames):
            dx, dy = lucas_kanade_shift(frames_gray[t - 1], frames_gray[t], reg=reg)
            mag = float(np.hypot(dx, dy))
            magnitudes.append(mag)
            shifts.append({"frame_idx": t, "dx": round(dx, 4), "dy": round(dy, 4), "mag_px": round(mag, 4)})

        peak_entry = max(shifts, key=lambda item: item["mag_px"])

        # [4단계] 피크 패닝 프레임의 광학 흐름 변위 벡터 오버레이 및 전체 프레임 크기 추이 시각화
        pt = int(peak_entry["frame_idx"])
        scale = 2
        curr_u8 = np.clip(frames_gray[pt], 0, 255).astype(np.uint8)
        pil_flow = Image.fromarray(np.stack([curr_u8, curr_u8, curr_u8], axis=-1)).resize(
            (curr_u8.shape[1] * scale, curr_u8.shape[0] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_flow)
        cx, cy = pil_flow.width // 2, pil_flow.height // 2
        vx, vy = peak_entry["dx"] * 8.0, peak_entry["dy"] * 8.0
        draw.line([(cx, cy), (cx + vx, cy + vy)], fill=(255, 70, 70), width=3)
        draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(60, 220, 120))
        draw.text((6, 6), f"dx={peak_entry['dx']:.2f}, dy={peak_entry['dy']:.2f}", fill=(255, 220, 40))

        out_path = plot_and_show_panels(
            [
                {"title": f"Peak Prev (t={pt - 1})", "image": frames_gray[pt - 1]},
                {"title": f"Peak Flow (t={pt})", "image": np.asarray(pil_flow, dtype=np.uint8)},
                {"title": "Flow Magnitude (px)", "y": magnitudes, "kind": "line"},
            ],
            "ch05_step02_optical_flow.png",
            suptitle="Ch05 Step02: Lucas-Kanade Optical Flow",
        )

    return {
        "step": "step02",
        "feature": "lucas_kanade_optical_flow",
        "backend": backend_name(),
        "frame_pairs": len(shifts),
        "regularization": float(reg),
        "mean_flow_mag_px": round(float(np.mean(magnitudes)), 4),
        "max_flow_mag_px": round(float(np.max(magnitudes)), 4),
        "peak_motion_frame": peak_entry["frame_idx"],
        "peak_motion_dx_dy": [peak_entry["dx"], peak_entry["dy"]],
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step02: Lucas-Kanade Optical Flow", run_step())

"""Ch03 Step 01: 정규화 RGB 컬러 히스토그램 + HOG 외관 특징 벡터 기반 Re-ID 코사인 유사도 비교.

기능 목적:
    바운딩박스 패치에서 색상 분포(RGB Color Histogram)와 윤곽/질감 방향(HOG)을 추출하여
    동일 객체(Same ID)와 타 객체(Different ID) 간의 외관 유사도를 정량 비교합니다.

핵심 수식/원리:
    1. L2 정규화 컬러 히스토그램:
       h_c(b) = count(pixel_c in bin_b),  v_color = concat(h_R, h_G, h_B) / ||concat(...)||_2
    2. 경량 HOG(Histogram of Oriented Gradients):
       G_x = I(y, x+1) - I(y, x-1),  G_y = I(y+1, x) - I(y-1, x)
       M = sqrt(G_x^2 + G_y^2),  theta = (atan2(G_y, G_x) * 180 / pi) mod 180
    3. 코사인 유사도(Cosine Similarity):
       sim(u, v) = (u · v) / (||u||_2 * ||v||_2)  (정규화 벡터에서는 내적 u · v 와 동일)

기존 파일과의 연결점:
    - `01_beginner.py`의 `color_histogram()` 기본 구현을 확장하여 HOG 결합 및 가려짐(t=12) 구간까지 검증합니다.
    - `02_expert.py`의 `color_histogram()` + `hog_descriptor()` 특징 추출 모듈을 독립 실행 단위로 분리했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


def _crop_box(frame: np.ndarray, box: list[float]) -> np.ndarray:
    """프레임 경계를 벗어나지 않도록 바운딩박스 패치를 안전하게 잘라냅니다."""
    h, w, _ = frame.shape
    x1 = int(np.clip(np.floor(box[0]), 0, w - 1))
    y1 = int(np.clip(np.floor(box[1]), 0, h - 1))
    x2 = int(np.clip(np.ceil(box[2]), x1 + 1, w))
    y2 = int(np.clip(np.ceil(box[3]), y1 + 1, h))
    return frame[y1:y2, x1:x2]


def extract_color_histogram(patch: np.ndarray, bins: int = 8) -> np.ndarray:
    """RGB 3채널 히스토그램을 연결(concat)하고 L2 정규화한 외관 벡터를 반환합니다."""
    hists = [np.histogram(patch[:, :, c], bins=bins, range=(0, 256))[0] for c in range(3)]
    vec = np.concatenate(hists).astype(np.float64)
    norm = float(np.linalg.norm(vec))
    return vec / norm if norm > 1e-8 else vec


def extract_hog_descriptor(patch: np.ndarray, bins: int = 8) -> np.ndarray:
    """중심 차분 그래디언트 크기·방향(0~180도 무부호) 기반 경량 HOG 벡터를 추출합니다."""
    gray = patch.mean(axis=-1).astype(np.float64)
    if gray.shape[0] < 3 or gray.shape[1] < 3:
        return np.zeros(bins, dtype=np.float64)
    gx = gray[1:-1, 2:] - gray[1:-1, :-2]
    gy = gray[2:, 1:-1] - gray[:-2, 1:-1]
    mag = np.hypot(gx, gy)
    ang = (np.degrees(np.arctan2(gy, gx)) + 180.0) % 180.0
    hist, _ = np.histogram(ang, bins=bins, range=(0.0, 180.0), weights=mag)
    norm = float(np.linalg.norm(hist))
    return hist / norm if norm > 1e-8 else hist


def extract_fused_reid_vector(
    patch: np.ndarray,
    color_bins: int = 8,
    hog_bins: int = 8,
    color_weight: float = 0.7,
) -> np.ndarray:
    """컬러 히스토그램(색상)과 HOG(에지 방향)를 가중 결합 후 L2 재정규화합니다."""
    c_vec = extract_color_histogram(patch, bins=color_bins) * np.sqrt(color_weight)
    h_vec = extract_hog_descriptor(patch, bins=hog_bins) * np.sqrt(1.0 - color_weight)
    fused = np.concatenate([c_vec, h_vec])
    norm = float(np.linalg.norm(fused))
    return fused / norm if norm > 1e-8 else fused


def cosine_similarity(u: np.ndarray, v: np.ndarray) -> float:
    """두 특징 벡터의 코사인 유사도를 계산합니다."""
    denom = float(np.linalg.norm(u) * np.linalg.norm(v))
    if denom < 1e-8:
        return 0.0
    return float(np.clip(np.dot(u, v) / denom, -1.0, 1.0))


def run_step() -> dict:
    """동일 ID vs 타 ID, 정상 vs 가려짐 프레임 간 Color/HOG/Fused Re-ID 코사인 유사도를 비교합니다."""
    seed_everything(42)
    seq = load_conveyor_mot_frames()
    mot = load_mot_detections_and_gt()
    frames = seq["frames"]
    mot_frames = mot["frames"]

    with measure_latency("step01_color_hist_and_hog_reid") as timer:
        # [1단계] 연속 프레임(t=0 -> t=1)에서 동일 객체와 타 객체의 패치 추출
        gt_t0 = {gt["track_id"]: gt["box"] for gt in mot_frames[0]["gt_tracks"]}
        gt_t1 = {gt["track_id"]: gt["box"] for gt in mot_frames[1]["gt_tracks"]}

        same_color_sims: list[float] = []
        same_hog_sims: list[float] = []
        same_fused_sims: list[float] = []
        for tid in (1, 2, 3):
            p0 = _crop_box(frames[0], gt_t0[tid])
            p1 = _crop_box(frames[1], gt_t1[tid])
            same_color_sims.append(cosine_similarity(extract_color_histogram(p0), extract_color_histogram(p1)))
            same_hog_sims.append(cosine_similarity(extract_hog_descriptor(p0), extract_hog_descriptor(p1)))
            same_fused_sims.append(cosine_similarity(extract_fused_reid_vector(p0), extract_fused_reid_vector(p1)))

        # [2단계] t=0 프레임 내 서로 다른 객체 쌍(1 vs 2, 1 vs 3, 2 vs 3)의 외관 유사도 계산
        diff_color_sims: list[float] = []
        diff_hog_sims: list[float] = []
        diff_fused_sims: list[float] = []
        for tid_a, tid_b in ((1, 2), (1, 3), (2, 3)):
            pa = _crop_box(frames[0], gt_t0[tid_a])
            pb = _crop_box(frames[0], gt_t0[tid_b])
            diff_color_sims.append(cosine_similarity(extract_color_histogram(pa), extract_color_histogram(pb)))
            diff_hog_sims.append(cosine_similarity(extract_hog_descriptor(pa), extract_hog_descriptor(pb)))
            diff_fused_sims.append(cosine_similarity(extract_fused_reid_vector(pa), extract_fused_reid_vector(pb)))

        # [3단계] 가려짐 구간(t=12, Track 2)에서 외관 유사도 저하 폭 확인
        gt_t12 = {gt["track_id"]: gt["box"] for gt in mot_frames[12]["gt_tracks"]}
        p2_clean = _crop_box(frames[0], gt_t0[2])
        p2_occ = _crop_box(frames[12], gt_t12[2])
        occ_same_sim = cosine_similarity(extract_fused_reid_vector(p2_clean), extract_fused_reid_vector(p2_occ))

        # [4단계] 프레임 0 패치, 가려짐 전후 패치, 컬러 히스토그램 및 Re-ID 코사인 유사도 시각화
        scale = 2
        pil_f0 = Image.fromarray(frames[0]).resize(
            (frames.shape[2] * scale, frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_f0)
        palette = {1: (255, 80, 80), 2: (60, 220, 110), 3: (80, 150, 255)}
        for tid in (1, 2, 3):
            bx = [float(v) * scale for v in gt_t0[tid]]
            draw.rectangle(bx, outline=palette[tid], width=2)
            draw.text((bx[0] + 2, max(0.0, bx[1] - 12)), f"T{tid}", fill=palette[tid])

        clean_tile = Image.fromarray(p2_clean).resize((96, 96), Image.Resampling.NEAREST)
        occ_tile = Image.fromarray(p2_occ).resize((96, 96), Image.Resampling.NEAREST)
        occ_pair = Image.new("RGB", (192, 96))
        occ_pair.paste(clean_tile, (0, 0))
        occ_pair.paste(occ_tile, (96, 0))

        c_same = round(float(np.mean(same_color_sims)), 4)
        c_diff = round(float(np.mean(diff_color_sims)), 4)
        h_same = round(float(np.mean(same_hog_sims)), 4)
        h_diff = round(float(np.mean(diff_hog_sims)), 4)
        f_same = round(float(np.mean(same_fused_sims)), 4)
        f_diff = round(float(np.mean(diff_fused_sims)), 4)

        out_path = plot_and_show_panels(
            [
                {"title": "Frame 0 GT Patches", "image": np.asarray(pil_f0, dtype=np.uint8)},
                {"title": "Track2 Clean vs Occ", "image": np.asarray(occ_pair, dtype=np.uint8)},
                {"title": "Track2 Color Hist (24d)", "y": extract_color_histogram(p2_clean).tolist(), "kind": "bar"},
                {
                    "title": "Re-ID Cosine Sim",
                    "y": [c_same, c_diff, h_same, h_diff, f_same, f_diff, round(occ_same_sim, 4)],
                    "x": ["C-S", "C-D", "H-S", "H-D", "F-S", "F-D", "Occ"],
                    "kind": "bar",
                },
            ],
            "ch06_step01_reid_hist_hog.png",
            suptitle="Ch06 Step01: Color Hist + HOG Re-ID Similarity",
        )

    return {
        "step": "step01",
        "feature": "color_hist_and_hog_reid",
        "data_source": "data/sequences/conveyor_mot_frames.npz",
        "color_cosine_same": c_same,
        "color_cosine_diff": c_diff,
        "hog_cosine_same": h_same,
        "hog_cosine_diff": h_diff,
        "fused_cosine_same": f_same,
        "fused_cosine_diff": f_diff,
        "occlusion_same_id_sim": round(occ_same_sim, 4),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch03 Step01: Color Hist + HOG Re-ID", run_step())

"""step04: IoU 비용 행렬(1 - IoU) + 헝가리안 알고리즘 최적 매칭 + SORT 다중 객체 생명주기 관리.

[학습 목표]
- 예측 트랙 집합 $M$개와 고신뢰도 검출 박스 $N$개 사이의 $M \\times N$ IoU 행렬을 일괄(Vectorized) 계산합니다.
- 비용 행렬 $C = 1 - \\mathrm{IoU}$에 대해 헝가리안 알고리즘(`scipy.optimize.linear_sum_assignment`)으로 전역 최적 1:1 매칭을 수행하고 `iou_threshold` 게이팅으로 오매칭을 걸러냅니다.
- 미매칭 검출은 신규 트랙 ID로 탄생(Birth)시키고, 연속 미갱신 횟수 `time_since_update > max_age`인 트랙은 소멸(Death)시키는 SORT 생명주기를 단독 실행합니다.

[01_beginner.py / 02_expert.py 연결점]
- `02_expert.py`의 `iou_batch` + `linear_sum_assignment` + 트랙 생명주기 관리 파트를 파일 I/O 없이 순수 MOT 알고리즘으로 분리했습니다.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import linear_sum_assignment

from shared.cv_backend import backend_name, plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


def iou_batch(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    """두 바운딩 박스 집합 (M, 4), (N, 4) 간 IoU 행렬 (M, N)을 계산합니다."""
    if len(boxes_a) == 0 or len(boxes_b) == 0:
        return np.zeros((len(boxes_a), len(boxes_b)), dtype=np.float32)
    xx1 = np.maximum(boxes_a[:, None, 0], boxes_b[None, :, 0])
    yy1 = np.maximum(boxes_a[:, None, 1], boxes_b[None, :, 1])
    xx2 = np.minimum(boxes_a[:, None, 2], boxes_b[None, :, 2])
    yy2 = np.minimum(boxes_a[:, None, 3], boxes_b[None, :, 3])
    inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
    area_a = np.maximum(0.0, (boxes_a[:, 2] - boxes_a[:, 0]) * (boxes_a[:, 3] - boxes_a[:, 1]))[:, None]
    area_b = np.maximum(0.0, (boxes_b[:, 2] - boxes_b[:, 0]) * (boxes_b[:, 3] - boxes_b[:, 1]))[None, :]
    union = area_a + area_b - inter
    return np.where(union > 0, inter / union, 0.0).astype(np.float32)


@dataclass
class SortTrack:
    """SORT 다중 객체 추적용 6차원 칼만 필터 트랙."""

    track_id: int
    box: np.ndarray
    age: int = 0
    hits: int = 1
    time_since_update: int = 0
    state: np.ndarray = field(init=False)
    cov: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        cx = 0.5 * (self.box[0] + self.box[2])
        cy = 0.5 * (self.box[1] + self.box[3])
        bw = max(1.0, self.box[2] - self.box[0])
        bh = max(1.0, self.box[3] - self.box[1])
        self.state = np.array([cx, cy, 0.0, 0.0, bw, bh], dtype=np.float64)
        self.cov = np.diag([10.0, 10.0, 25.0, 25.0, 10.0, 10.0])

    def predict(self) -> np.ndarray:
        f_mat = np.eye(6, dtype=np.float64)
        f_mat[0, 2] = 1.0
        f_mat[1, 3] = 1.0
        q_mat = np.diag([0.5, 0.5, 2.0, 2.0, 0.5, 0.5])
        self.state = f_mat @ self.state
        self.cov = f_mat @ self.cov @ f_mat.T + q_mat
        self.age += 1
        self.time_since_update += 1
        return self.to_box()

    def update(self, det_box: np.ndarray) -> None:
        h_mat = np.array(
            [
                [1, 0, 0, 0, 0, 0],
                [0, 1, 0, 0, 0, 0],
                [0, 0, 0, 0, 1, 0],
                [0, 0, 0, 0, 0, 1],
            ],
            dtype=np.float64,
        )
        r_mat = np.diag([2.0, 2.0, 4.0, 4.0])
        z = np.array(
            [
                0.5 * (det_box[0] + det_box[2]),
                0.5 * (det_box[1] + det_box[3]),
                max(1.0, det_box[2] - det_box[0]),
                max(1.0, det_box[3] - det_box[1]),
            ],
            dtype=np.float64,
        )
        y = z - h_mat @ self.state
        s_mat = h_mat @ self.cov @ h_mat.T + r_mat
        k_gain = self.cov @ h_mat.T @ np.linalg.inv(s_mat)
        self.state = self.state + k_gain @ y
        self.cov = (np.eye(6) - k_gain @ h_mat) @ self.cov
        self.hits += 1
        self.time_since_update = 0

    def to_box(self) -> np.ndarray:
        cx, cy, _, _, bw, bh = self.state
        return np.array([cx - bw / 2.0, cy - bh / 2.0, cx + bw / 2.0, cy + bh / 2.0], dtype=np.float32)


def run_step(high_conf_thresh: float = 0.5, iou_threshold: float = 0.2, max_age: int = 5) -> dict:
    """IoU 비용 행렬 + 헝가리안 매칭 기반 SORT 다중 객체 추적을 실행하고 통계를 반환합니다."""
    seed_everything(42)

    with measure_latency("ch02_step04_hungarian_iou_sort") as timer:
        mot_data = load_mot_detections_and_gt()
        frames = mot_data["frames"]

        tracks: list[SortTrack] = []
        next_id = 1
        total_matches = 0
        pruned_tracks = 0
        iou_scores: list[float] = []
        active_per_frame: list[float] = []

        for f_meta in frames:
            # [1단계] 저신뢰 오탐(예: conf=0.18 클러터)을 배제하기 위한 검출 신뢰도 필터링
            high_dets = [d["box"] for d in f_meta["detections"] if d["conf"] >= high_conf_thresh]
            dets = np.array(high_dets, dtype=np.float32) if high_dets else np.empty((0, 4), dtype=np.float32)

            # [2단계] 기존 모든 트랙의 다음 프레임 위치 예측(Predict)
            pred_boxes = (
                np.array([tr.predict() for tr in tracks], dtype=np.float32)
                if tracks
                else np.empty((0, 4), dtype=np.float32)
            )

            # [3단계] IoU 비용 행렬(1 - IoU) 구성 및 헝가리안 알고리즘 최적 1:1 할당
            iou_mat = iou_batch(pred_boxes, dets)
            matched_det: set[int] = set()
            if iou_mat.size > 0:
                row_ind, col_ind = linear_sum_assignment(1.0 - iou_mat)
                for r, c in zip(row_ind, col_ind):
                    if iou_mat[r, c] >= iou_threshold:
                        tracks[r].update(dets[c])
                        matched_det.add(int(c))
                        total_matches += 1
                        iou_scores.append(float(iou_mat[r, c]))

            # [4단계] 생명주기 관리: 미매칭 검출 -> 신규 트랙 탄생(Birth), 장기간 미갱신 트랙 -> 소멸(Death)
            for c in range(len(dets)):
                if c not in matched_det:
                    tracks.append(SortTrack(track_id=next_id, box=dets[c]))
                    next_id += 1

            alive_tracks: list[SortTrack] = []
            for tr in tracks:
                if tr.time_since_update <= max_age:
                    alive_tracks.append(tr)
                else:
                    pruned_tracks += 1
            tracks = alive_tracks
            active_per_frame.append(float(sum(1 for tr in tracks if tr.time_since_update == 0)))

        # [5단계] 최종 프레임 활성 SORT 트랙 박스 및 프레임별 활성 트랙 수·매칭 IoU 추이 시각화
        seq_frames = load_conveyor_mot_frames()["frames"]
        scale = 2
        pil_sort = Image.fromarray(seq_frames[-1]).resize(
            (seq_frames.shape[2] * scale, seq_frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_sort)
        for tr in tracks:
            bx = tr.to_box() * scale
            draw.rectangle([float(bx[0]), float(bx[1]), float(bx[2]), float(bx[3])], outline=(50, 230, 110), width=2)
            draw.text((float(bx[0]) + 2, max(0.0, float(bx[1]) - 12)), f"ID:{tr.track_id}", fill=(255, 220, 40))

        out_path = plot_and_show_panels(
            [
                {"title": "SORT Tracks (Last Frame)", "image": np.asarray(pil_sort, dtype=np.uint8)},
                {"title": "Active Tracks / Frame", "y": active_per_frame, "kind": "line"},
                {"title": "Matched IoU Trend", "y": iou_scores[:60] if iou_scores else [0.0], "kind": "line"},
            ],
            "ch05_step04_hungarian_sort.png",
            suptitle="Ch05 Step04: Hungarian IoU SORT Tracking",
        )

    return {
        "step": "step04",
        "feature": "hungarian_iou_sort",
        "backend": backend_name(),
        "num_frames": len(frames),
        "total_ids_created": next_id - 1,
        "active_tracks_end": len(tracks),
        "pruned_tracks": pruned_tracks,
        "total_matches": total_matches,
        "mean_matched_iou": round(float(np.mean(iou_scores)) if iou_scores else 0.0, 4),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("ch02 step04: Hungarian IoU SORT", run_step())

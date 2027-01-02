"""Ch04 Step 04: OC-SORT 속도 방향 일관성 비용 & 4종 트래커(SORT/ByteTrack/BoT-SORT/OC-SORT) 벤치마크.

기능 목적:
    1) 칼만 필터 상태 예측이 가려짐 구간에서 표류(Drift)하는 약점을 보완하는 OC-SORT의
       관측 중심 속도 방향 일관성 비용(Observation-Centric Momentum / Velocity Consistency)을 계산합니다.
    2) 동일 시퀀스에서 `sort`, `bytetrack`, `botsort`, `ocsort` 4종 트래커를 실행하여
       MOTA, IDSW, 생성 ID 수, 2단계 복구 건수, ID 유지율(ID Retention)을 정량 벤치마킹합니다.

핵심 수식/원리:
    1. 관측 중심 속도 방향 일관성 비용 (OC-SORT OCM):
       v_hat = v / ||v||_2,   Δc = c_det - c_last,   d_hat = Δc / ||Δc||_2
       C_vel = 0.5 * (1 - cos(v_hat, d_hat)) ∈ [0, 1]
       (트랙이 진행하던 방향과 일치하면 0.0, 정반대 방향이면 1.0)
    2. 4종 트래커 핵심 차이:
       - sort: High-conf 단일 매칭 + 순수 IoU
       - bytetrack: 2-Stage (High -> Low) 매칭 + IoU
       - botsort: 2-Stage + Affine CMC + L2 Re-ID 융합
       - ocsort: 2-Stage + 관측 중심 운동 투영 + 속도 방향 일관성 비용

기존 파일과의 연결점:
    - `02_expert.py`의 `velocity_consistency_cost()`와 `_run_tracker_mode()` 벤치마크를 통합 비교합니다.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from scipy.optimize import linear_sum_assignment

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_mot_detections_and_gt


@dataclass
class TrackState:
    track_id: int
    box: np.ndarray
    embedding: np.ndarray
    velocity: np.ndarray = field(default_factory=lambda: np.zeros(2, dtype=np.float32))
    age_since_update: int = 0
    history: list[np.ndarray] = field(default_factory=list)

    def center(self) -> np.ndarray:
        return np.array(
            [0.5 * (self.box[0] + self.box[2]), 0.5 * (self.box[1] + self.box[3])],
            dtype=np.float32,
        )


def iou_batch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)), dtype=np.float32)
    xx1 = np.maximum(a[:, None, 0], b[None, :, 0])
    yy1 = np.maximum(a[:, None, 1], b[None, :, 1])
    xx2 = np.minimum(a[:, None, 2], b[None, :, 2])
    yy2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.maximum(0.0, xx2 - xx1) * np.maximum(0.0, yy2 - yy1)
    area_a = np.maximum(0.0, (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]))[:, None]
    area_b = np.maximum(0.0, (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]))[None, :]
    union = area_a + area_b - inter
    return np.where(union > 0, inter / union, 0.0).astype(np.float32)


def l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=-1, keepdims=True)
    return np.where(norms > 1e-8, vecs / norms, 0.0).astype(np.float32)


def apply_affine_cmc(boxes: np.ndarray, affine_2x3: np.ndarray) -> np.ndarray:
    if len(boxes) == 0:
        return boxes.copy()
    ones = np.ones((len(boxes), 1), dtype=np.float32)
    p1 = np.hstack([boxes[:, :2], ones]) @ affine_2x3.T
    p2 = np.hstack([boxes[:, 2:], ones]) @ affine_2x3.T
    return np.hstack([np.minimum(p1, p2), np.maximum(p1, p2)]).astype(np.float32)


def velocity_consistency_cost(tracks: list[TrackState], det_boxes: np.ndarray) -> np.ndarray:
    """관측 중심(Observation-Centric) 속도 방향 일관성 비용 행렬을 계산합니다."""
    if not tracks or len(det_boxes) == 0:
        return np.zeros((len(tracks), len(det_boxes)), dtype=np.float32)
    det_centers = np.column_stack(
        [0.5 * (det_boxes[:, 0] + det_boxes[:, 2]), 0.5 * (det_boxes[:, 1] + det_boxes[:, 3])]
    ).astype(np.float32)
    cost = np.zeros((len(tracks), len(det_boxes)), dtype=np.float32)
    for i, tr in enumerate(tracks):
        v_norm = float(np.linalg.norm(tr.velocity))
        if v_norm < 1e-3:
            continue
        v_hat = tr.velocity / v_norm
        last_c = tr.center()
        for j, dc in enumerate(det_centers):
            disp = dc - last_c
            d_norm = float(np.linalg.norm(disp))
            if d_norm >= 1e-3:
                cos_ang = float(np.clip(np.dot(v_hat, disp / d_norm), -1.0, 1.0))
                cost[i, j] = 0.5 * (1.0 - cos_ang)
    return cost


def _match_stage(cost: np.ndarray, thresh: float) -> tuple[list[tuple[int, int]], list[int], list[int]]:
    if cost.size == 0:
        return [], list(range(cost.shape[0])), list(range(cost.shape[1]))
    rows, cols = linear_sum_assignment(cost)
    matched: list[tuple[int, int]] = []
    matched_r: set[int] = set()
    matched_c: set[int] = set()
    for r, c in zip(rows, cols):
        if cost[r, c] <= thresh:
            matched.append((int(r), int(c)))
            matched_r.add(int(r))
            matched_c.add(int(c))
    return (
        matched,
        [i for i in range(cost.shape[0]) if i not in matched_r],
        [j for j in range(cost.shape[1]) if j not in matched_c],
    )


def _run_tracker_mode(mot_frames: list[dict], mode: str) -> dict:
    high_thresh, low_thresh, match_cost_thresh, max_age = 0.5, 0.2, 0.78, 5
    reid_weight, oc_vel_weight = 0.45, 0.25
    tracks: list[TrackState] = []
    next_id = 1
    matches = stage2_recoveries = gt_total = fp = fn = idsw = 0
    last_gid_to_tid: dict[int, int] = {}

    for fr in mot_frames:
        gt_map = {int(gt["track_id"]): np.array(gt["center"], dtype=np.float32) for gt in fr["gt_tracks"]}
        gt_total += len(gt_map)
        aff = np.array(fr["affine_2x3"], dtype=np.float32)
        dets = fr["detections"]

        for tr in tracks:
            tr.age_since_update += 1
            if mode == "botsort":
                tr.box = apply_affine_cmc(tr.box[None, :], aff)[0]
            elif mode == "ocsort":
                dx, dy = tr.velocity[0], tr.velocity[1]
                tr.box = tr.box + np.array([dx, dy, dx, dy], dtype=np.float32)

        high_dets = [d for d in dets if float(d["conf"]) >= high_thresh]
        low_dets = [d for d in dets if low_thresh <= float(d["conf"]) < high_thresh]

        def build_cost(tr_list: list[TrackState], d_list: list[dict]) -> np.ndarray:
            if not tr_list or not d_list:
                return np.zeros((len(tr_list), len(d_list)), dtype=np.float32)
            t_boxes = np.array([t.box for t in tr_list], dtype=np.float32)
            d_boxes = np.array([d["box"] for d in d_list], dtype=np.float32)
            iou_cost = 1.0 - iou_batch(t_boxes, d_boxes)
            if mode == "botsort":
                t_emb = l2_normalize(np.array([t.embedding for t in tr_list], dtype=np.float32))
                d_emb = l2_normalize(np.array([d["embedding"] for d in d_list], dtype=np.float32))
                cos_cost = 0.5 * (1.0 - np.clip(t_emb @ d_emb.T, -1.0, 1.0))
                return ((1.0 - reid_weight) * iou_cost + reid_weight * cos_cost).astype(np.float32)
            if mode == "ocsort":
                vel_cost = velocity_consistency_cost(tr_list, d_boxes)
                return ((1.0 - oc_vel_weight) * iou_cost + oc_vel_weight * vel_cost).astype(np.float32)
            return iou_cost

        def apply_update(tr: TrackState, det: dict) -> None:
            new_box = np.array(det["box"], dtype=np.float32)
            new_c = np.array([0.5 * (new_box[0] + new_box[2]), 0.5 * (new_box[1] + new_box[3])], dtype=np.float32)
            if tr.history:
                tr.velocity = 0.5 * tr.velocity + 0.5 * (new_c - tr.history[-1])
            tr.history.append(new_c)
            tr.box = new_box
            tr.embedding = l2_normalize((0.7 * tr.embedding + 0.3 * np.array(det["embedding"], dtype=np.float32))[None, :])[0]
            tr.age_since_update = 0

        m1, un_tr, un_hd = _match_stage(build_cost(tracks, high_dets), match_cost_thresh)
        for r, c in m1:
            apply_update(tracks[r], high_dets[c])
            matches += 1

        if mode in {"bytetrack", "botsort", "ocsort"} and un_tr and low_dets:
            sub_tracks = [tracks[i] for i in un_tr]
            m2, still_un, _ = _match_stage(build_cost(sub_tracks, low_dets), match_cost_thresh)
            for sr, lc in m2:
                apply_update(sub_tracks[sr], low_dets[lc])
                matches += 1
                stage2_recoveries += 1
            un_tr = [un_tr[sr] for sr in still_un]

        for c in un_hd:
            d = high_dets[c]
            tr = TrackState(next_id, np.array(d["box"], dtype=np.float32), np.array(d["embedding"], dtype=np.float32))
            tr.history.append(tr.center())
            tracks.append(tr)
            next_id += 1

        tracks = [tr for tr in tracks if tr.age_since_update <= max_age]
        active = [tr for tr in tracks if tr.age_since_update == 0]
        used_t: set[int] = set()
        for gid, gc in gt_map.items():
            best_t, best_d = None, float("inf")
            for idx, tr in enumerate(active):
                if idx in used_t:
                    continue
                dist = float(np.linalg.norm(tr.center() - gc))
                if dist < best_d:
                    best_d, best_t = dist, idx
            if best_t is not None and best_d <= 12.0:
                used_t.add(best_t)
                tid = active[best_t].track_id
                if gid in last_gid_to_tid and last_gid_to_tid[gid] != tid:
                    idsw += 1
                last_gid_to_tid[gid] = tid
            else:
                fn += 1
        fp += len(active) - len(used_t)

    mota = 1.0 - (fn + fp + idsw) / max(1, gt_total)
    id_retention = 1.0 - (idsw / max(1, matches))
    return {
        "total_ids_created": next_id - 1,
        "matches": matches,
        "stage2_recoveries": stage2_recoveries,
        "fp": fp,
        "fn": fn,
        "idsw": idsw,
        "mota": round(float(mota), 4),
        "id_retention_rate": round(float(id_retention), 4),
    }


def run_step() -> dict:
    """OC-SORT 방향 일관성 비용 단위 검증 및 4종 트래커 벤치마크 결과를 반환합니다."""
    seed_everything(42)
    mot = load_mot_detections_and_gt()
    mot_frames = mot["frames"]

    with measure_latency("step04_ocsort_velocity_benchmark") as timer:
        # [1단계] OC-SORT 속도 방향 일관성 비용 단위 테스트 (정방향 vs 역방향)
        sample_tr = TrackState(
            track_id=1,
            box=np.array([10.0, 10.0, 24.0, 24.0], dtype=np.float32),
            embedding=np.ones(16, dtype=np.float32),
            velocity=np.array([2.0, 2.0], dtype=np.float32),
        )
        cand_boxes = np.array(
            [
                [14.0, 14.0, 28.0, 28.0],  # 속도 방향과 일치(+x, +y)
                [6.0, 6.0, 20.0, 20.0],    # 속도 방향과 정반대(-x, -y)
            ],
            dtype=np.float32,
        )
        vel_costs = velocity_consistency_cost([sample_tr], cand_boxes)[0]

        # [2단계] 동일 시퀀스 4종 트래커 비교 벤치마크
        modes = ("sort", "bytetrack", "botsort", "ocsort")
        benchmark = {m: _run_tracker_mode(mot_frames, m) for m in modes}
        best_tracker = max(benchmark.items(), key=lambda kv: (kv[1]["mota"], -kv[1]["idsw"]))[0]

        # [3단계] 4종 트래커 MOTA·IDSW·ID 유지율 및 OC-SORT 속도 방향 비용 시각화
        labels = ["SORT", "Byte", "BoT", "OC"]
        out_path = plot_and_show_panels(
            [
                {"title": "4-Tracker MOTA", "y": [benchmark[m]["mota"] for m in modes], "x": labels, "kind": "bar"},
                {"title": "4-Tracker IDSW", "y": [float(benchmark[m]["idsw"]) for m in modes], "x": labels, "kind": "bar"},
                {"title": "ID Retention Rate", "y": [benchmark[m]["id_retention_rate"] for m in modes], "x": labels, "kind": "bar"},
                {
                    "title": "OCM Vel Cost",
                    "y": [round(float(vel_costs[0]), 4), round(float(vel_costs[1]), 4)],
                    "x": ["Aligned", "Opposite"],
                    "kind": "bar",
                },
            ],
            "ch07_step04_ocsort_benchmark.png",
            suptitle="Ch07 Step04: OC-SORT & 4-Tracker Benchmark",
        )

    return {
        "step": "step04",
        "feature": "ocsort_velocity_benchmark",
        "sample_vel_cost_aligned": round(float(vel_costs[0]), 4),
        "sample_vel_cost_opposite": round(float(vel_costs[1]), 4),
        "benchmark": benchmark,
        "best_mota_tracker": best_tracker,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch04 Step04: OC-SORT & 4-Tracker Benchmark", run_step())

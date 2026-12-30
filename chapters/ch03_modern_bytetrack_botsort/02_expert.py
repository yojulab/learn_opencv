"""Ch03 Expert: SORT vs ByteTrack vs BoT-SORT(Affine CMC + Re-ID) vs OC-SORT(방향 일관성) 비교."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from pydantic import BaseModel, Field
from scipy.optimize import linear_sum_assignment

from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import OUTPUT_DIR, load_mot_detections_and_gt


class BotSortConfig(BaseModel):
    high_thresh: float = Field(default=0.5, gt=0.0, lt=1.0)
    low_thresh: float = Field(default=0.2, gt=0.0, lt=1.0)
    reid_weight: float = Field(default=0.45, ge=0.0, le=1.0)
    oc_vel_weight: float = Field(default=0.25, ge=0.0, le=1.0)
    match_cost_thresh: float = Field(default=0.78, gt=0.0, le=1.0)
    max_age: int = Field(default=5, ge=1, le=20)
    seed: int = Field(default=42)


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
    return np.where(norms > 1e-8, vecs / norms, 0.0)


def apply_affine_cmc(boxes: np.ndarray, affine_2x3: np.ndarray) -> np.ndarray:
    """2x3 아핀 변환 행렬을 바운딩 박스 양 끝점에 적용하여 카메라 모션을 보정합니다."""
    if len(boxes) == 0:
        return boxes.copy()
    p1 = np.hstack([boxes[:, :2], np.ones((len(boxes), 1))]) @ affine_2x3.T
    p2 = np.hstack([boxes[:, 2:], np.ones((len(boxes), 1))]) @ affine_2x3.T
    return np.hstack([np.minimum(p1, p2), np.maximum(p1, p2)]).astype(np.float32)


def velocity_consistency_cost(tracks: list[TrackState], det_boxes: np.ndarray) -> np.ndarray:
    """OC-SORT Observation-Centric 속도 방향 일관성 비용 행렬 (0: 일치, 1: 반대)."""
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
            if d_norm < 1e-3:
                cost[i, j] = 0.0
            else:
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
    unmatched_r = [i for i in range(cost.shape[0]) if i not in matched_r]
    unmatched_c = [j for j in range(cost.shape[1]) if j not in matched_c]
    return matched, unmatched_r, unmatched_c


def _run_tracker_mode(mot_frames: list[dict], mode: str, cfg: BotSortConfig) -> dict:
    """동일 시퀀스에서 sort / bytetrack / botsort / ocsort 트래커를 실행하고 지표를 반환합니다."""
    tracks: list[TrackState] = []
    next_id = 1
    matches = 0
    stage2_recoveries = 0
    gt_total = 0
    fp = fn = idsw = 0
    last_gid_to_tid: dict[int, int] = {}

    for fr in mot_frames:
        gt_map = {gt["track_id"]: np.array(gt["center"], dtype=np.float32) for gt in fr["gt_tracks"]}
        gt_total += len(gt_map)
        aff = np.array(fr["affine_2x3"], dtype=np.float32)
        dets = fr["detections"]

        # Predict / CMC
        for tr in tracks:
            tr.age_since_update += 1
            if mode == "botsort":
                tr.box = apply_affine_cmc(tr.box[None, :], aff)[0]
            elif mode == "ocsort":
                # Observation-centric momentum projection
                dx, dy = tr.velocity[0], tr.velocity[1]
                tr.box = tr.box + np.array([dx, dy, dx, dy], dtype=np.float32)

        high_dets = [d for d in dets if d["conf"] >= cfg.high_thresh]
        low_dets = [d for d in dets if cfg.low_thresh <= d["conf"] < cfg.high_thresh]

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
                return ((1.0 - cfg.reid_weight) * iou_cost + cfg.reid_weight * cos_cost).astype(np.float32)
            if mode == "ocsort":
                vel_cost = velocity_consistency_cost(tr_list, d_boxes)
                return ((1.0 - cfg.oc_vel_weight) * iou_cost + cfg.oc_vel_weight * vel_cost).astype(np.float32)
            return iou_cost

        def apply_update(tr: TrackState, det: dict) -> None:
            new_box = np.array(det["box"], dtype=np.float32)
            new_c = np.array([0.5 * (new_box[0] + new_box[2]), 0.5 * (new_box[1] + new_box[3])], dtype=np.float32)
            if tr.history:
                tr.velocity = 0.5 * tr.velocity + 0.5 * (new_c - tr.history[-1])
            tr.history.append(new_c)
            tr.box = new_box
            tr.embedding = l2_normalize(0.7 * tr.embedding + 0.3 * np.array(det["embedding"], dtype=np.float32))
            tr.age_since_update = 0

        # Stage 1 (high-conf)
        cost_s1 = build_cost(tracks, high_dets)
        matched_s1, unmatched_tr, unmatched_hd = _match_stage(cost_s1, cfg.match_cost_thresh)
        for r, c in matched_s1:
            apply_update(tracks[r], high_dets[c])
            matches += 1

        # Stage 2 (low-conf recovery for ByteTrack / BoT-SORT / OC-SORT)
        if mode in {"bytetrack", "botsort", "ocsort"} and unmatched_tr and low_dets:
            sub_tracks = [tracks[i] for i in unmatched_tr]
            cost_s2 = build_cost(sub_tracks, low_dets)
            matched_s2, still_unmatched_sub, _ = _match_stage(cost_s2, cfg.match_cost_thresh)
            for sr, lc in matched_s2:
                apply_update(sub_tracks[sr], low_dets[lc])
                matches += 1
                stage2_recoveries += 1
            unmatched_tr = [unmatched_tr[sr] for sr in still_unmatched_sub]

        # Spawn new tracks from unmatched high-conf detections
        for c in unmatched_hd:
            d = high_dets[c]
            b = np.array(d["box"], dtype=np.float32)
            tr = TrackState(next_id, b, np.array(d["embedding"], dtype=np.float32))
            tr.history.append(tr.center())
            tracks.append(tr)
            next_id += 1

        # Prune stale tracks
        tracks = [tr for tr in tracks if tr.age_since_update <= cfg.max_age]

        # Evaluate active tracks against GT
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
    return {
        "mode": mode,
        "total_ids_created": next_id - 1,
        "matches": matches,
        "stage2_recoveries": stage2_recoveries,
        "fp": fp,
        "fn": fn,
        "idsw": idsw,
        "mota": round(float(mota), 4),
    }


def run_expert(config: BotSortConfig | None = None) -> dict:
    cfg = config or BotSortConfig()
    seed_everything(cfg.seed)
    mot = load_mot_detections_and_gt()
    mot_frames = mot["frames"]

    with measure_latency("ch03_bytetrack_botsort_ocsort") as timer:
        comparison = {
            m: _run_tracker_mode(mot_frames, m, cfg)
            for m in ("sort", "bytetrack", "botsort", "ocsort")
        }

        # CMC effectiveness on sharpest pan frame (t=10)
        f9 = mot_frames[9]
        f10 = mot_frames[10]
        aff = np.array(f10["affine_2x3"], dtype=np.float32)
        raw_boxes = np.array([gt["box"] for gt in f9["gt_tracks"]], dtype=np.float32)
        cmc_boxes = apply_affine_cmc(raw_boxes, aff)
        det_boxes = np.array([gt["box"] for gt in f10["gt_tracks"]], dtype=np.float32)
        mean_iou_no_cmc = float(np.mean(np.diag(iou_batch(raw_boxes, det_boxes))))
        mean_iou_with_cmc = float(np.mean(np.diag(iou_batch(cmc_boxes, det_boxes))))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / "ch03_mot_comparison.json"
    result = {
        "mode": "expert",
        "data_source": "data/sequences/mot_detections_and_gt.json",
        "num_frames": len(mot_frames),
        "mean_iou_no_cmc": round(mean_iou_no_cmc, 4),
        "mean_iou_with_cmc": round(mean_iou_with_cmc, 4),
        "comparison": comparison,
        "output_path": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    print_report("Ch03 Expert Report", run_expert())

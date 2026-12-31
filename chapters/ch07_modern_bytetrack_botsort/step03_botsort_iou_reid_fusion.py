"""Ch04 Step 03: BoT-SORT 기하 IoU 비용 + L2 Re-ID 코사인 외관 비용 게이팅 및 융합.

기능 목적:
    위치(IoU) 정보만 사용하면 객체 교차·가려짐·카메라 지터 상황에서 오매칭(IDSW)이 발생하기 쉽습니다.
    BoT-SORT의 핵심인 L2 정규화 Re-ID 코사인 외관 비용과 IoU 비용의 게이팅·융합 행렬을 구축하고
    단독 IoU 매칭 대비 Re-ID 융합 매칭의 안정성을 정량 검증합니다.

핵심 수식/원리:
    1. 기하학적 비용 (IoU Cost):
       C_iou(i, j) = 1 - IoU(T_i, D_j)
    2. Re-ID 외관 비용 (Cosine Cost):
       e_hat = e / ||e||_2,   C_cos(i, j) = 0.5 * (1 - e_hat_i · e_hat_j) ∈ [0, 1]
    3. 게이팅 및 융합 (Gating & Fusion):
       - IoU 게이트(IoU < iou_gate) 또는 외관 게이트(C_cos > emb_gate)를 초과한 쌍은 비용을 1.0(거부) 처리
       - 융합 비용: C_fused = (1 - w_reid) * C_iou + w_reid * C_cos
    4. EMA 외관 특징 갱신:
       e_track <- norm(0.7 * e_track + 0.3 * e_det)

기존 파일과의 연결점:
    - `02_expert.py`의 `l2_normalize()` 및 `botsort` 비용 행렬 생성부를 독립 모듈로 분리·심화했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_mot_detections_and_gt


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
    """행별 L2 정규화를 수행합니다."""
    norms = np.linalg.norm(vecs, axis=-1, keepdims=True)
    return np.where(norms > 1e-8, vecs / norms, 0.0).astype(np.float32)


def build_botsort_cost_matrix(
    track_boxes: np.ndarray,
    det_boxes: np.ndarray,
    track_embs: np.ndarray,
    det_embs: np.ndarray,
    reid_weight: float = 0.45,
    iou_gate: float = 0.05,
    cos_gate: float = 0.35,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """IoU 비용과 L2 Re-ID 코사인 비용을 게이팅·결합한 BoT-SORT 융합 비용 행렬을 생성합니다."""
    iou_mat = iou_batch(track_boxes, det_boxes)
    iou_cost = 1.0 - iou_mat

    t_norm = l2_normalize(track_embs)
    d_norm = l2_normalize(det_embs)
    cos_sim = np.clip(t_norm @ d_norm.T, -1.0, 1.0)
    cos_cost = 0.5 * (1.0 - cos_sim)

    fused = (1.0 - reid_weight) * iou_cost + reid_weight * cos_cost
    # 게이팅: 위치가 너무 멀거나(IoU < iou_gate) 외관이 완전히 다른(cos_cost > cos_gate) 후보 차단
    invalid_mask = (iou_mat < iou_gate) | (cos_cost > cos_gate)
    gated_count = int(np.sum(invalid_mask))
    fused_gated = np.where(invalid_mask, 1.0, fused).astype(np.float32)
    return fused_gated, iou_cost.astype(np.float32), cos_cost.astype(np.float32), gated_count


def run_step() -> dict:
    """전 프레임 연속 매칭에서 IoU 단독 vs BoT-SORT(IoU + L2 Re-ID 융합) 비용·매칭 결과를 비교합니다."""
    seed_everything(42)
    mot = load_mot_detections_and_gt()
    mot_frames = mot["frames"]
    reid_weight = 0.45
    match_thresh = 0.78

    with measure_latency("step03_botsort_iou_reid_fusion") as timer:
        # [1단계] t=0 GT를 초기 트랙으로 설정하고 EMA 임베딩 추적 유지
        init_gt = mot_frames[0]["gt_tracks"]
        track_boxes = np.array([g["box"] for g in init_gt], dtype=np.float32)
        track_embs = l2_normalize(np.array([g["embedding"] for g in init_gt], dtype=np.float32))
        track_gids = [int(g["track_id"]) for g in init_gt]

        same_cos_costs: list[float] = []
        diff_cos_costs: list[float] = []
        iou_only_correct = 0
        botsort_correct = 0
        total_gated_pairs = 0
        sample_fused_cost: np.ndarray | None = None

        # [2단계] t=1..29 프레임별 IoU 단독 vs BoT-SORT 융합 매칭 정확도 비교
        for fr in mot_frames[1:]:
            dets = fr["detections"]
            if not dets:
                continue
            det_boxes = np.array([d["box"] for d in dets], dtype=np.float32)
            det_embs = l2_normalize(np.array([d["embedding"] for d in dets], dtype=np.float32))
            det_gids = [int(d["gt_id"]) for d in dets]

            fused_cost, iou_cost, cos_cost, gated_cnt = build_botsort_cost_matrix(
                track_boxes, det_boxes, track_embs, det_embs, reid_weight=reid_weight
            )
            if int(fr["frame_idx"]) == 15 or sample_fused_cost is None:
                sample_fused_cost = fused_cost.copy()
            total_gated_pairs += gated_cnt

            for i, tgid in enumerate(track_gids):
                for j, dgid in enumerate(det_gids):
                    if dgid == -1:
                        continue
                    if tgid == dgid:
                        same_cos_costs.append(float(cos_cost[i, j]))
                    else:
                        diff_cos_costs.append(float(cos_cost[i, j]))

            # IoU 단독 매칭
            r_iou, c_iou = linear_sum_assignment(iou_cost)
            for r, c in zip(r_iou, c_iou):
                if iou_cost[r, c] <= match_thresh and track_gids[r] == det_gids[c]:
                    iou_only_correct += 1

            # BoT-SORT 융합 매칭 + EMA 특징 갱신
            r_bot, c_bot = linear_sum_assignment(fused_cost)
            for r, c in zip(r_bot, c_bot):
                if fused_cost[r, c] <= match_thresh:
                    if track_gids[r] == det_gids[c]:
                        botsort_correct += 1
                    track_boxes[r] = det_boxes[c]
                    track_embs[r] = l2_normalize((0.7 * track_embs[r] + 0.3 * det_embs[c])[None, :])[0]

        # [3단계] 융합 비용 행렬 히트맵, 동일/타 ID 코사인 비용 및 매칭 정확도 비교 시각화
        cost_mat = sample_fused_cost if sample_fused_cost is not None else np.zeros((3, 3), dtype=np.float32)
        heat_rgb = np.zeros((*cost_mat.shape, 3), dtype=np.uint8)
        heat_rgb[..., 0] = np.clip(cost_mat * 255.0, 0, 255).astype(np.uint8)
        heat_rgb[..., 1] = np.clip((1.0 - cost_mat) * 210.0, 0, 255).astype(np.uint8)
        heat_rgb[..., 2] = 70
        heat_resized = np.asarray(Image.fromarray(heat_rgb).resize((192, 192), Image.Resampling.NEAREST), dtype=np.uint8)

        same_cos = round(float(np.mean(same_cos_costs)), 4)
        diff_cos = round(float(np.mean(diff_cos_costs)), 4)
        out_path = plot_and_show_panels(
            [
                {"title": "Fused Cost Matrix (t=15)", "image": heat_resized},
                {"title": "Cosine Cost (Same/Diff)", "y": [same_cos, diff_cos], "x": ["Same ID", "Diff ID"], "kind": "bar"},
                {
                    "title": "Correct Matches",
                    "y": [float(iou_only_correct), float(botsort_correct)],
                    "x": ["IoU Only", "BoT-SORT"],
                    "kind": "bar",
                },
            ],
            "ch07_step03_botsort_fusion.png",
            suptitle="Ch07 Step03: BoT-SORT IoU + Re-ID Cost Fusion",
        )

    return {
        "step": "step03",
        "feature": "botsort_iou_reid_fusion",
        "reid_weight": reid_weight,
        "mean_same_id_cos_cost": same_cos,
        "mean_diff_id_cos_cost": diff_cos,
        "iou_only_matches": iou_only_correct,
        "botsort_fused_matches": botsort_correct,
        "gated_pairs_count": total_gated_pairs,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch04 Step03: BoT-SORT IoU + Re-ID Fusion", run_step())

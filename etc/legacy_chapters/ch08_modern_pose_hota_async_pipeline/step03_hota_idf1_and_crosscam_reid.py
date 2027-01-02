"""Ch05 Step 03: HOTA(DetA·AssA 기하평균) & IDF1 산출 및 Cross-Camera Re-ID 글로벌 ID 매칭.

기능 목적:
    1) 고전 MOTA가 ID 일관성보다 검출 오차에 치우치는 한계를 보완하는 IDF1과
       검출 정확도(DetA)·연관 정확도(AssA)를 균형 있게 반영하는 HOTA 지표를 직접 구현합니다.
    2) 복수 카메라(Cam-A, Cam-B) 로그에서 시간 동기화 허용 오차(|dt| <= 0.25s)와
       L2 정규화 Re-ID 임베딩 코사인 유사도를 결합해 동일 작업자의 글로벌 ID를 매칭합니다.

핵심 수식/원리:
    1. HOTA (Higher Order Tracking Accuracy):
       DetA = IDTP / (IDTP + IDFP + IDFN)
       AssA = mean_{(g, p)} ( c(g, p) / (|g| + |p| - c(g, p)) )   (Jaccard 기반 연관 일관성)
       HOTA = sqrt(DetA * AssA)
    2. IDF1:
       IDF1 = (2 * IDTP) / (|GT| + |Pred|)
    3. Cross-Camera Temporal-Gated Re-ID:
       |ts_A - ts_B| <= max_dt_sec 조건을 만족하는 후보 중에서만 코사인 유사도 최대쌍 매칭
       (예: ts=3.50인 B_stale 후보는 외관이 같아도 시간창 위반으로 차단)

기존 파일과의 연결점:
    - `02_expert.py`의 `compute_idf1_and_hota()` 및 `cross_camera_reid()`를 독립 검증하며,
      인위적 ID Switch 시나리오에서 DetA vs AssA 분해 민감도까지 함께 비교합니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_worker_keypoints_seq


def compute_idf1_and_hota(
    gt_frames: list[dict[int, int]],
    pred_frames: list[dict[int, int]],
) -> dict[str, float]:
    """슬롯별 GT/예측 ID 매핑 시퀀스로부터 DetA, AssA, HOTA, IDF1을 산출합니다."""
    idtp = idfp = idfn = 0
    pair_counts: dict[tuple[int, int], int] = {}
    gt_total = pred_total = 0

    for g_map, p_map in zip(gt_frames, pred_frames):
        gt_total += len(g_map)
        pred_total += len(p_map)
        for slot, gid in g_map.items():
            if slot in p_map:
                pid = p_map[slot]
                pair_counts[(gid, pid)] = pair_counts.get((gid, pid), 0) + 1
                idtp += 1
            else:
                idfn += 1
        for slot in p_map:
            if slot not in g_map:
                idfp += 1

    det_a = idtp / max(1, idtp + idfp + idfn)
    gt_counts: dict[int, int] = {}
    pred_counts: dict[int, int] = {}
    for (gid, pid), cnt in pair_counts.items():
        gt_counts[gid] = gt_counts.get(gid, 0) + cnt
        pred_counts[pid] = pred_counts.get(pid, 0) + cnt

    ass_scores = [
        cnt / max(1, gt_counts[gid] + pred_counts[pid] - cnt)
        for (gid, pid), cnt in pair_counts.items()
    ]
    ass_a = float(np.mean(ass_scores)) if ass_scores else 0.0
    hota = float(np.sqrt(max(0.0, det_a * ass_a)))
    idf1 = (2.0 * idtp) / max(1, gt_total + pred_total)
    return {
        "det_a": round(det_a, 4),
        "ass_a": round(ass_a, 4),
        "hota": round(hota, 4),
        "idf1": round(idf1, 4),
    }


def cross_camera_reid(
    cam_a_records: list[dict],
    cam_b_records: list[dict],
    max_dt_sec: float = 0.25,
    sim_threshold: float = 0.75,
) -> tuple[list[dict], list[str]]:
    """시간 동기화 허용 오차(|dt| <= max_dt_sec) 내 L2 코사인 Re-ID 매칭 및 만료 후보를 기록합니다."""
    matches: list[dict] = []
    rejected_stale: set[str] = set()

    for global_idx, ra in enumerate(cam_a_records, start=1):
        ea = np.asarray(ra["embedding"], dtype=np.float32)
        ea = ea / (float(np.linalg.norm(ea)) + 1e-8)
        best_sim, best_rb = -1.0, None
        for rb in cam_b_records:
            dt = abs(float(ra["ts"]) - float(rb["ts"]))
            if dt > max_dt_sec:
                rejected_stale.add(str(rb["id"]))
                continue
            eb = np.asarray(rb["embedding"], dtype=np.float32)
            eb = eb / (float(np.linalg.norm(eb)) + 1e-8)
            sim = float(np.dot(ea, eb))
            if sim > best_sim:
                best_sim, best_rb = sim, rb
        if best_rb is not None and best_sim >= sim_threshold:
            rejected_stale.discard(str(best_rb["id"]))
            matches.append(
                {
                    "global_id": f"G-{global_idx:03d}",
                    "cam_a_id": str(ra["id"]),
                    "cam_b_id": str(best_rb["id"]),
                    "dt_sec": round(abs(float(ra["ts"]) - float(best_rb["ts"])), 3),
                    "cosine_sim": round(best_sim, 4),
                }
            )
    return matches, sorted(rejected_stale)


def run_step() -> dict:
    """HOTA/IDF1 지표 산출, IDSW 민감도 비교 및 Cross-Camera Re-ID 매칭을 실행합니다."""
    seed_everything(42)
    data = load_worker_keypoints_seq()

    with measure_latency("step03_hota_idf1_and_crosscam_reid") as timer:
        # [1단계] 원본 예측 로그에 대한 DetA / AssA / HOTA / IDF1 산출
        gt_frames = [{int(k): int(v) for k, v in m.items()} for m in data["gt_id_frames"]]
        pred_frames = [{int(k): int(v) for k, v in m.items()} for m in data["pred_id_frames"]]
        hota_metrics = compute_idf1_and_hota(gt_frames, pred_frames)

        # [2단계] t>=15 구간에서 슬롯 1의 ID가 20 -> 99로 전환된 IDSW 시나리오와 AssA 민감도 비교
        idsw_pred_frames = []
        for idx, p_map in enumerate(pred_frames):
            copied = dict(p_map)
            if idx >= 15 and 1 in copied:
                copied[1] = 99
            idsw_pred_frames.append(copied)
        idsw_metrics = compute_idf1_and_hota(gt_frames, idsw_pred_frames)

        # [3단계] Cam-A <-> Cam-B Cross-Camera 타임스탬프 Re-ID 매칭 (B_stale 차단 확인)
        reid_matches, rejected_stale = cross_camera_reid(
            data["cam_a_log"],
            data["cam_b_log"],
            max_dt_sec=0.25,
            sim_threshold=0.75,
        )

        # [4단계] 정상 vs IDSW 민감도 HOTA/IDF1 비교 및 Cross-Cam Re-ID 코사인 유사도 시각화
        metric_keys = ["det_a", "ass_a", "hota", "idf1"]
        metric_labels = ["DetA", "AssA", "HOTA", "IDF1"]
        out_path = plot_and_show_panels(
            [
                {"title": "Clean HOTA / IDF1", "y": [hota_metrics[k] for k in metric_keys], "x": metric_labels, "kind": "bar"},
                {"title": "On-IDSW Sensitivity", "y": [idsw_metrics[k] for k in metric_keys], "x": metric_labels, "kind": "bar"},
                {
                    "title": "Cross-Cam Re-ID Sim",
                    "y": [m["cosine_sim"] for m in reid_matches] if reid_matches else [0.0],
                    "x": [m["global_id"] for m in reid_matches] if reid_matches else ["none"],
                    "kind": "bar",
                },
            ],
            "ch08_step03_hota_crosscam.png",
            suptitle="Ch08 Step03: HOTA / IDF1 & Cross-Camera Re-ID",
        )

    return {
        "step": "step03",
        "feature": "hota_idf1_and_crosscam_reid",
        "hota_metrics": hota_metrics,
        "idsw_sensitivity_metrics": idsw_metrics,
        "assa_drop_on_idsw": round(hota_metrics["ass_a"] - idsw_metrics["ass_a"], 4),
        "cross_cam_matches": reid_matches,
        "cross_cam_match_count": len(reid_matches),
        "rejected_stale_candidates": rejected_stale,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch05 Step03: HOTA/IDF1 & Cross-Cam Re-ID", run_step())

"""Ch04 Step 01: ByteTrack 2단계 연관(Two-Stage Association) 기반 가려짐 트랙 복구.

기능 목적:
    일반적인 SORT 계열 트래커가 신뢰도 임계값(예: conf < 0.5) 미만의 검출을 모두 버려서
    가려짐(Occlusion) 구간에 트랙이 끊기는 문제를 해결하는 ByteTrack의 핵심 원리를 실습합니다.

핵심 수식/원리:
    1. 검출 분리 (Detection Partitioning):
       D_high = {d | conf >= tau_high}   (예: 0.5 이상)
       D_low  = {d | tau_low <= conf < tau_high}  (예: 0.2 <= conf < 0.5)
    2. 1차 매칭 (High-Confidence Association):
       기존 트랙 T와 D_high 간 IoU 비용 행렬 (1 - IoU)에 헝가리안 할당 적용
    3. 2차 매칭 (Low-Confidence Recovery):
       1차에서 매칭되지 않은 트랙 T_unmatched를 버리지 않고 D_low와 2차 헝가리안 매칭하여
       가려짐 구간(t=12..15)에서도 트랙 ID 단절을 복구합니다.

기존 파일과의 연결점:
    - `01_beginner.py`의 단일 프레임(t=12) 2단계 매칭을 전체 가려짐 윈도우(t=12..15) 및
      전체 30프레임 시퀀스 비교(High-Only SORT vs ByteTrack)로 확장했습니다.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import linear_sum_assignment

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


def iou_batch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """두 바운딩박스 집합 (N, 4), (M, 4) 간의 쌍별 IoU 행렬 (N, M)을 계산합니다."""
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


def _hungarian_iou_match(
    track_boxes: np.ndarray,
    det_boxes: np.ndarray,
    iou_thresh: float = 0.25,
) -> tuple[list[tuple[int, int]], list[int], list[int]]:
    """IoU 비용 행렬 (1 - IoU)에 헝가리안 알고리즘을 적용해 매칭 쌍을 반환합니다."""
    if len(track_boxes) == 0 or len(det_boxes) == 0:
        return [], list(range(len(track_boxes))), list(range(len(det_boxes)))
    cost = 1.0 - iou_batch(track_boxes, det_boxes)
    rows, cols = linear_sum_assignment(cost)
    max_cost = 1.0 - iou_thresh
    matched: list[tuple[int, int]] = []
    matched_r: set[int] = set()
    matched_c: set[int] = set()
    for r, c in zip(rows, cols):
        if cost[r, c] <= max_cost:
            matched.append((int(r), int(c)))
            matched_r.add(int(r))
            matched_c.add(int(c))
    unmatched_r = [i for i in range(len(track_boxes)) if i not in matched_r]
    unmatched_c = [j for j in range(len(det_boxes)) if j not in matched_c]
    return matched, unmatched_r, unmatched_c


def _simulate_sequence(
    mot_frames: list[dict],
    use_stage2: bool,
    high_thresh: float = 0.5,
    low_thresh: float = 0.2,
    iou_thresh: float = 0.22,
    max_age: int = 5,
) -> dict:
    """전체 시퀀스에서 High-Only(SORT) vs ByteTrack(2-Stage) 추적 결과를 비교합니다."""
    tracks: list[dict] = []
    next_id = 1
    stage1_matches = 0
    stage2_recoveries = 0
    occlusion_log: list[dict] = []
    fn_count = 0

    for fr in mot_frames:
        t = int(fr["frame_idx"])
        dets = fr["detections"]
        high_dets = [d for d in dets if float(d["conf"]) >= high_thresh]
        low_dets = [d for d in dets if low_thresh <= float(d["conf"]) < high_thresh]

        for tr in tracks:
            tr["age"] += 1

        t_boxes = np.array([tr["box"] for tr in tracks], dtype=np.float32) if tracks else np.zeros((0, 4), dtype=np.float32)
        h_boxes = np.array([d["box"] for d in high_dets], dtype=np.float32) if high_dets else np.zeros((0, 4), dtype=np.float32)

        # [1단계] 고신뢰도(D_high) 1차 매칭
        m1, un_tr, un_hd = _hungarian_iou_match(t_boxes, h_boxes, iou_thresh=iou_thresh)
        s1_ids: list[int] = []
        for r, c in m1:
            tracks[r]["box"] = np.array(high_dets[c]["box"], dtype=np.float32)
            tracks[r]["age"] = 0
            s1_ids.append(tracks[r]["id"])
            stage1_matches += 1

        # [2단계] 미매칭 트랙과 저신뢰도(D_low) 2차 매칭 (ByteTrack 핵심)
        s2_ids: list[int] = []
        if use_stage2 and un_tr and low_dets:
            sub_boxes = np.array([tracks[i]["box"] for i in un_tr], dtype=np.float32)
            l_boxes = np.array([d["box"] for d in low_dets], dtype=np.float32)
            m2, still_un, _ = _hungarian_iou_match(sub_boxes, l_boxes, iou_thresh=iou_thresh)
            for sr, lc in m2:
                tr = tracks[un_tr[sr]]
                tr["box"] = np.array(low_dets[lc]["box"], dtype=np.float32)
                tr["age"] = 0
                s2_ids.append(tr["id"])
                stage2_recoveries += 1
            un_tr = [un_tr[sr] for sr in still_un]

        # [3단계] 미매칭 고신뢰도 검출에서 신규 트랙 생성 및 수명 초과 트랙 제거
        for c in un_hd:
            tracks.append({"id": next_id, "box": np.array(high_dets[c]["box"], dtype=np.float32), "age": 0})
            next_id += 1
        tracks = [tr for tr in tracks if tr["age"] <= max_age]

        active_count = sum(1 for tr in tracks if tr["age"] == 0)
        fn_count += max(0, len(fr["gt_tracks"]) - active_count)
        if 12 <= t <= 15:
            occlusion_log.append(
                {"frame_idx": t, "stage1_ids": s1_ids, "stage2_recovered_ids": s2_ids, "active_tracks": active_count}
            )

    return {
        "total_ids_created": next_id - 1,
        "stage1_matches": stage1_matches,
        "stage2_recoveries": stage2_recoveries,
        "fn_count": fn_count,
        "occlusion_log": occlusion_log,
    }


def run_step() -> dict:
    """가려짐 구간(t=12..15)에서 ByteTrack 2단계 매칭의 트랙 단절 복구 효과를 검증합니다."""
    seed_everything(42)
    mot = load_mot_detections_and_gt()
    mot_frames = mot["frames"]

    with measure_latency("step01_bytetrack_two_stage_assoc") as timer:
        high_only = _simulate_sequence(mot_frames, use_stage2=False)
        bytetrack = _simulate_sequence(mot_frames, use_stage2=True)
        frame12_entry = next(x for x in bytetrack["occlusion_log"] if x["frame_idx"] == 12)

        # [4단계] 가려짐 프레임(t=12) Stage1(초록)/Stage2(노랑) 매칭 박스 및 FN·ID 비교 시각화
        seq_frames = load_conveyor_mot_frames()["frames"]
        scale = 2
        pil_f12 = Image.fromarray(seq_frames[12]).resize(
            (seq_frames.shape[2] * scale, seq_frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_f12)
        for det in mot_frames[12]["detections"]:
            conf = float(det["conf"])
            bx = [float(v) * scale for v in det["box"]]
            if conf >= 0.5:
                draw.rectangle(bx, outline=(50, 225, 110), width=2)
                draw.text((bx[0] + 2, max(0.0, bx[1] - 12)), f"H:{conf:.2f}", fill=(50, 225, 110))
            elif conf >= 0.2:
                draw.rectangle(bx, outline=(255, 210, 40), width=2)
                draw.text((bx[0] + 2, max(0.0, bx[1] - 12)), f"L:{conf:.2f}", fill=(255, 210, 40))

        out_path = plot_and_show_panels(
            [
                {"title": "Frame 12 High/Low Dets", "image": np.asarray(pil_f12, dtype=np.uint8)},
                {
                    "title": "FN: HighOnly vs ByteTrack",
                    "y": [float(high_only["fn_count"]), float(bytetrack["fn_count"])],
                    "x": ["HighOnly", "ByteTrack"],
                    "kind": "bar",
                },
                {
                    "title": "IDs: HighOnly vs ByteTrack",
                    "y": [float(high_only["total_ids_created"]), float(bytetrack["total_ids_created"])],
                    "x": ["HighOnly", "ByteTrack"],
                    "kind": "bar",
                },
            ],
            "ch07_step01_bytetrack_2stage.png",
            suptitle="Ch07 Step01: ByteTrack Two-Stage Association",
        )

    return {
        "step": "step01",
        "feature": "bytetrack_two_stage_assoc",
        "occlusion_window": [12, 15],
        "frame12_stage1_matched": frame12_entry["stage1_ids"],
        "frame12_stage2_recovered": frame12_entry["stage2_recovered_ids"],
        "high_only_fn": high_only["fn_count"],
        "bytetrack_fn": bytetrack["fn_count"],
        "total_stage2_recoveries": bytetrack["stage2_recoveries"],
        "high_only_ids_created": high_only["total_ids_created"],
        "bytetrack_ids_created": bytetrack["total_ids_created"],
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch04 Step01: ByteTrack Two-Stage Association", run_step())

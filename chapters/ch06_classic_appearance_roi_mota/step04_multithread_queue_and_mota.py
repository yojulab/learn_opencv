"""Ch03 Step 04: threading + queue.Queue 생산자-소비자 파이프라인 & CLEAR MOT(MOTA/MOTP/IDSW/FM) 평가.

기능 목적:
    1) 영상 획득(Producer)과 특징 추출/추론(Consumer)을 `queue.Queue`로 분리하여
       배압(Backpressure) 제어 및 스레드 안전 집계를 구현합니다.
    2) 고전 다중 객체 추적 표준 평가 지표인 MOTA, MOTP, IDSW, Fragmentation(FM)을
       가려짐/오검출 포함 기준선 vs 복구 시나리오에서 직접 계산·비교합니다.

핵심 수식/원리:
    1. Producer-Consumer Queue:
       유한 버퍼(`maxsize=8`)로 프레임 폭주를 방지하고, 종료 센티넬(`None`)과 `task_done()`으로
       모든 프레임이 누락 없이 처리되도록 동기화합니다.
    2. CLEAR MOT 지표:
       - MOTA = 1 - (FN + FP + IDSW) / sum_t(GT_t)  (종합 추적 정확도)
       - MOTP = mean(d_{t,i})                        (매칭된 쌍의 평균 위치 정밀도, 낮을수록 정밀)
       - IDSW: 동일 GT에 매칭된 예측 ID가 이전 프레임과 달라진 횟수
       - FM (Fragmentation): 추적이 끊겼다가(untracked) 다시 이어진(tracked) 단절 횟수

기존 파일과의 연결점:
    - `02_expert.py`의 `_process_frames_multithreaded()`와 `evaluate_mot_log()`를 독립 파이프라인으로 정리했습니다.
"""

from __future__ import annotations

import queue
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np

from shared.cv_backend import plot_and_show_panels
from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import load_conveyor_mot_frames, load_mot_detections_and_gt


@dataclass
class MotMetrics:
    gt_count: int
    fp: int
    fn: int
    idsw: int
    fragmentations: int
    mota: float
    motp: float


def run_threaded_frame_pipeline(frames: np.ndarray, mot_frames: list[dict], queue_maxsize: int = 8) -> dict:
    """threading.Thread + queue.Queue 기반 생산자-소비자 프레임 처리 파이프라인."""
    frame_q: queue.Queue[dict | None] = queue.Queue(maxsize=queue_maxsize)
    lock = threading.Lock()
    processed_frames = 0
    processed_objects = 0
    mean_intensities: list[float] = []

    def producer() -> None:
        for t, f_meta in enumerate(mot_frames):
            frame_q.put({"idx": t, "frame": frames[t], "meta": f_meta})
        frame_q.put(None)  # 소비자 종료를 알리는 센티넬

    def consumer() -> None:
        nonlocal processed_frames, processed_objects
        while True:
            item = frame_q.get()
            if item is None:
                frame_q.task_done()
                break
            frame = item["frame"]
            n_objs = len(item["meta"]["gt_tracks"])
            brightness = float(np.mean(frame))
            with lock:
                processed_frames += 1
                processed_objects += n_objs
                mean_intensities.append(brightness)
            frame_q.task_done()

    t_prod = threading.Thread(target=producer, daemon=True)
    t_cons = threading.Thread(target=consumer, daemon=True)
    t_prod.start()
    t_cons.start()
    t_prod.join()
    t_cons.join()
    frame_q.join()

    return {
        "processed_frames": processed_frames,
        "processed_objects": processed_objects,
        "queue_maxsize": queue_maxsize,
        "mean_frame_brightness": round(float(np.mean(mean_intensities)) if mean_intensities else 0.0, 3),
    }


def evaluate_mot_log(
    gt_frames: list[dict[int, tuple[float, float]]],
    pred_frames: list[dict[int, tuple[float, float]]],
    dist_threshold: float = 10.0,
) -> MotMetrics:
    """프레임별 GT/예측 중심점 매핑으로부터 MOTA, MOTP, IDSW, Fragmentation을 산출합니다."""
    gt_total = fp = fn = idsw = fm = 0
    last_match: dict[int, int] = {}
    prev_tracked: set[int] = set()
    seen_tracked: set[int] = set()
    matched_dists: list[float] = []

    for gt_map, pred_map in zip(gt_frames, pred_frames):
        gt_total += len(gt_map)
        used_pred: set[int] = set()
        curr_tracked: set[int] = set()

        for gid, gpos in gt_map.items():
            best_pid, best_dist = None, float("inf")
            for pid, ppos in pred_map.items():
                if pid in used_pred:
                    continue
                d = float(np.hypot(gpos[0] - ppos[0], gpos[1] - ppos[1]))
                if d < best_dist:
                    best_dist, best_pid = d, pid

            if best_pid is not None and best_dist <= dist_threshold:
                used_pred.add(best_pid)
                curr_tracked.add(gid)
                matched_dists.append(best_dist)
                if gid in last_match and last_match[gid] != best_pid:
                    idsw += 1
                if gid in seen_tracked and gid not in prev_tracked:
                    fm += 1
                last_match[gid] = best_pid
                seen_tracked.add(gid)
            else:
                fn += 1

        fp += len(pred_map) - len(used_pred)
        prev_tracked = curr_tracked

    mota = 1.0 - (fn + fp + idsw) / max(1, gt_total)
    motp = float(np.mean(matched_dists)) if matched_dists else 0.0
    return MotMetrics(gt_total, fp, fn, idsw, fm, round(mota, 4), round(motp, 4))


def run_step() -> dict:
    """멀티스레드 프레임 큐 처리와 Baseline vs Recovered MOTA 지표를 비교합니다."""
    seed_everything(42)
    seq = load_conveyor_mot_frames()
    mot_data = load_mot_detections_and_gt()
    frames = seq["frames"]
    mot_frames = mot_data["frames"]

    with measure_latency("step04_multithread_queue_and_mota") as timer:
        # [1단계] 생산자-소비자 큐 기반 프레임 처리 실행
        pipeline_stats = run_threaded_frame_pipeline(frames, mot_frames, queue_maxsize=8)

        # [2단계] 기준선(t=14 미검출 + t>=15 IDSW + 클러터 FP 포함) vs ID 복구 시나리오 구성
        gt_log: list[dict[int, tuple[float, float]]] = []
        baseline_pred_log: list[dict[int, tuple[float, float]]] = []
        recovered_pred_log: list[dict[int, tuple[float, float]]] = []

        for fr in mot_frames:
            gt_log.append({int(gt["track_id"]): (float(gt["center"][0]), float(gt["center"][1])) for gt in fr["gt_tracks"]})
            base_map: dict[int, tuple[float, float]] = {}
            rec_map: dict[int, tuple[float, float]] = {}
            for det_i, det in enumerate(fr["detections"]):
                cx = 0.5 * (float(det["box"][0]) + float(det["box"][2]))
                cy = 0.5 * (float(det["box"][1]) + float(det["box"][3]))
                gid = int(det["gt_id"])
                if gid == -1:
                    base_map[900 + det_i] = (cx, cy)  # 저신뢰도 FP 클러터 포함
                elif gid == 2 and fr["frame_idx"] >= 15:
                    base_map[99] = (cx, cy)  # 가려짐 후 ID Switch 발생 모사
                    rec_map[gid * 10] = (cx, cy)
                else:
                    base_map[gid * 10] = (cx, cy)
                    rec_map[gid * 10] = (cx, cy)
            baseline_pred_log.append(base_map)
            recovered_pred_log.append(rec_map)

        # [3단계] CLEAR MOT 지표 산출
        base_m = evaluate_mot_log(gt_log, baseline_pred_log)
        rec_m = evaluate_mot_log(gt_log, recovered_pred_log)

        # [4단계] MOTA 개선 비교, 기준선 오차 항목, 큐 처리 프레임 밝기 추이 시각화
        frame_brightness = [float(np.mean(fr)) for fr in frames]
        out_path = plot_and_show_panels(
            [
                {"title": "MOTA: Base vs Recovered", "y": [base_m.mota, rec_m.mota], "x": ["Baseline", "Recovered"], "kind": "bar"},
                {
                    "title": "Baseline Error Counts",
                    "y": [float(base_m.fp), float(base_m.fn), float(base_m.idsw), float(base_m.fragmentations)],
                    "x": ["FP", "FN", "IDSW", "FM"],
                    "kind": "bar",
                },
                {"title": "Queue Frame Brightness", "y": frame_brightness, "kind": "line"},
            ],
            "ch06_step04_queue_mota.png",
            suptitle="Ch06 Step04: Multithread Queue & CLEAR MOT",
        )

    return {
        "step": "step04",
        "feature": "multithread_queue_and_mota",
        "processed_frames": pipeline_stats["processed_frames"],
        "processed_objects": pipeline_stats["processed_objects"],
        "queue_maxsize": pipeline_stats["queue_maxsize"],
        "baseline_mota": base_m.mota,
        "baseline_motp": base_m.motp,
        "baseline_idsw": base_m.idsw,
        "baseline_fm": base_m.fragmentations,
        "baseline_fp": base_m.fp,
        "baseline_fn": base_m.fn,
        "recovered_mota": rec_m.mota,
        "recovered_idsw": rec_m.idsw,
        "mota_gain": round(rec_m.mota - base_m.mota, 4),
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch03 Step04: Multithread Queue & MOTA", run_step())

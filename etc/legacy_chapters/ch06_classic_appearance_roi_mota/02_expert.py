"""Ch02 Expert: Color Hist + HOG 외관 매칭, 마할라노비스 게이팅, Two-Stream 분류, 멀티스레드 큐, ROI/MOTA & 궤적 시각화."""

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
from PIL import Image, ImageDraw
from pydantic import BaseModel, Field

from shared.env_config import measure_latency, print_report, seed_everything
from shared.lecture_data import OUTPUT_DIR, load_conveyor_mot_frames, load_mot_detections_and_gt


class RoiEvalConfig(BaseModel):
    """외관 게이팅, ROI 및 MOTA 평가 설정."""

    mahal_threshold_sq: float = Field(default=9.488, gt=0.0)  # chi2(df=4, p=0.95)
    bins: int = Field(default=8, ge=4, le=32)
    hog_bins: int = Field(default=8, ge=4, le=18)
    seed: int = Field(default=42)


@dataclass
class MotMetrics:
    gt_count: int
    fp: int
    fn: int
    idsw: int
    fragmentations: int
    mota: float
    motp: float


def color_histogram(patch: np.ndarray, bins: int = 8) -> np.ndarray:
    vec = np.concatenate([np.histogram(patch[:, :, c], bins=bins, range=(0, 256))[0] for c in range(3)]).astype(np.float64)
    total = float(np.sum(vec))
    return vec / total if total > 0 else vec


def hog_descriptor(patch: np.ndarray, bins: int = 8) -> np.ndarray:
    """경량 그래디언트 방향 히스토그램(HOG) 디스크립터."""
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


def two_stream_action_classifier(spatial_patch: np.ndarray, flow_dx: float, flow_dy: float) -> str:
    """공간 스트림(평균 밝기/엣지) + 모션 스트림(광학 흐름 속도) 결합 클래식 행동 분류기."""
    spatial_energy = float(np.std(spatial_patch.mean(axis=-1)))
    speed = float(np.hypot(flow_dx, flow_dy))
    if speed < 0.8:
        return "idle"
    if speed >= 2.2 and spatial_energy >= 5.0:
        return "fast_convey"
    return "moving"


def mahalanobis_sq(delta: np.ndarray, cov: np.ndarray, eps: float = 1e-4) -> float:
    """특이 행렬 폴백을 포함한 제곱 마할라노비스 거리를 계산합니다."""
    reg_cov = cov + np.eye(cov.shape[0], dtype=np.float64) * eps
    try:
        inv_cov = np.linalg.inv(reg_cov)
    except np.linalg.LinAlgError:
        inv_cov = np.linalg.pinv(reg_cov)
    return float(delta.T @ inv_cov @ delta)


def ccw(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
) -> bool:
    return (ccw(p1, q1, q2) * ccw(p2, q1, q2) < 0) and (ccw(p1, p2, q1) * ccw(p1, p2, q2) < 0)


def point_in_polygon(pt: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    """Ray-Casting 알고리즘으로 다각형 ROI 내부 여부를 판정합니다."""
    x, y = pt
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        intersects = ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) + 1e-12) + xi)
        if intersects:
            inside = not inside
        j = i
    return inside


def evaluate_mot_log(
    gt_frames: list[dict[int, tuple[float, float]]],
    pred_frames: list[dict[int, tuple[float, float]]],
    dist_threshold: float = 10.0,
) -> MotMetrics:
    """프레임별 GT/예측 중심점 로그로부터 MOTA/MOTP/IDSW/FM을 산출합니다."""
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


def _crop_box(frame: np.ndarray, box: list[float]) -> np.ndarray:
    h, w, _ = frame.shape
    x1, y1 = int(np.clip(np.floor(box[0]), 0, w - 1)), int(np.clip(np.floor(box[1]), 0, h - 1))
    x2, y2 = int(np.clip(np.ceil(box[2]), x1 + 1, w)), int(np.clip(np.ceil(box[3]), y1 + 1, h))
    return frame[y1:y2, x1:x2]


def _render_trajectory_grid(
    last_frame: np.ndarray,
    trajectories: dict[int, list[tuple[float, float]]],
    gate_line: tuple[tuple[float, float], tuple[float, float]],
    roi_poly: list[tuple[float, float]],
    out_path: Path,
) -> None:
    scale = 4
    base = Image.fromarray(last_frame).resize((last_frame.shape[1] * scale, last_frame.shape[0] * scale), Image.NEAREST)
    draw = ImageDraw.Draw(base)

    # Virtual line & ROI polygon
    draw.line(
        [(gate_line[0][0] * scale, gate_line[0][1] * scale), (gate_line[1][0] * scale, gate_line[1][1] * scale)],
        fill=(255, 220, 40),
        width=3,
    )
    scaled_poly = [(x * scale, y * scale) for x, y in roi_poly]
    draw.polygon(scaled_poly, outline=(0, 255, 255), width=2)

    palette = {1: (255, 80, 80), 2: (80, 255, 110), 3: (90, 150, 255)}
    for tid, pts in trajectories.items():
        if len(pts) >= 2:
            draw.line([(x * scale, y * scale) for x, y in pts], fill=palette.get(tid, (255, 255, 255)), width=3)
        if pts:
            lx, ly = pts[-1][0] * scale, pts[-1][1] * scale
            draw.ellipse((lx - 5, ly - 5, lx + 5, ly + 5), fill=palette.get(tid, (255, 255, 255)))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    base.save(out_path)


def _process_frames_multithreaded(
    frames: np.ndarray,
    mot_frames: list[dict],
    bins: int,
    hog_bins: int,
) -> dict:
    """threading + queue.Queue 기반 프레임 비동기 병렬 처리 파이프라인."""
    frame_q: queue.Queue[dict | None] = queue.Queue(maxsize=8)
    action_counts: dict[str, int] = {}
    hog_norms: list[float] = []
    processed = 0
    lock = threading.Lock()

    def producer() -> None:
        for t, f_meta in enumerate(mot_frames):
            frame_q.put({"idx": t, "frame": frames[t], "meta": f_meta})
        frame_q.put(None)

    def consumer() -> None:
        nonlocal processed
        prev_centers: dict[int, tuple[float, float]] = {}
        while True:
            item = frame_q.get()
            if item is None:
                frame_q.task_done()
                break
            frame = item["frame"]
            for gt in item["meta"]["gt_tracks"]:
                tid = gt["track_id"]
                cx, cy = gt["center"]
                patch = _crop_box(frame, gt["box"])
                hog_vec = hog_descriptor(patch, bins=hog_bins)
                dx = cx - prev_centers[tid][0] if tid in prev_centers else 0.0
                dy = cy - prev_centers[tid][1] if tid in prev_centers else 0.0
                prev_centers[tid] = (cx, cy)
                action = two_stream_action_classifier(patch, dx, dy)
                with lock:
                    hog_norms.append(float(np.linalg.norm(hog_vec)))
                    action_counts[action] = action_counts.get(action, 0) + 1
            with lock:
                processed += 1
            frame_q.task_done()

    t_prod = threading.Thread(target=producer, daemon=True)
    t_cons = threading.Thread(target=consumer, daemon=True)
    t_prod.start()
    t_cons.start()
    t_prod.join()
    t_cons.join()
    return {
        "processed_frames": processed,
        "action_counts": action_counts,
        "mean_hog_norm": round(float(np.mean(hog_norms)) if hog_norms else 0.0, 4),
    }


def run_expert(config: RoiEvalConfig | None = None) -> dict:
    cfg = config or RoiEvalConfig()
    seed_everything(cfg.seed)

    seq = load_conveyor_mot_frames()
    mot_data = load_mot_detections_and_gt()
    frames = seq["frames"]
    mot_frames = mot_data["frames"]

    with measure_latency("ch02_appearance_roi_mota") as timer:
        # 1) 컬러 히스토그램 외관 유사도 (Bhattacharyya coefficient) + HOG
        f0_gt = mot_frames[0]["gt_tracks"]
        f1_gt = mot_frames[1]["gt_tracks"]
        p_same1 = _crop_box(frames[0], f0_gt[0]["box"])
        p_same2 = _crop_box(frames[1], f1_gt[0]["box"])
        p_other = _crop_box(frames[0], f0_gt[2]["box"])
        h1, h2, h3 = (
            color_histogram(p_same1, cfg.bins),
            color_histogram(p_same2, cfg.bins),
            color_histogram(p_other, cfg.bins),
        )
        bhatt_same = float(np.sum(np.sqrt(h1 * h2)))
        bhatt_other = float(np.sum(np.sqrt(h1 * h3)))

        # 2) 멀티스레드 큐 + Two-Stream 행동 분류 + HOG
        thread_stats = _process_frames_multithreaded(frames, mot_frames, cfg.bins, cfg.hog_bins)

        # 3) 마할라노비스 게이팅
        cov = np.diag([4.0, 4.0, 16.0, 16.0])
        in_gate_d2 = mahalanobis_sq(np.array([1.5, -1.0, 2.0, 1.0]), cov)
        out_gate_d2 = mahalanobis_sq(np.array([8.0, 7.0, 10.0, -5.0]), cov)

        # 4) CCW 가상선 카운팅 & Ray-Casting ROI 침입 감지
        gate_line = (tuple(mot_data["virtual_line"][0]), tuple(mot_data["virtual_line"][1]))
        roi_poly = [tuple(p) for p in mot_data["roi_polygon"]]
        trajectories: dict[int, list[tuple[float, float]]] = {1: [], 2: [], 3: []}
        for fr in mot_frames:
            for gt in fr["gt_tracks"]:
                trajectories[gt["track_id"]].append((float(gt["center"][0]), float(gt["center"][1])))

        in_count = out_count = roi_intrusions = 0
        for tid, pts in trajectories.items():
            for i in range(len(pts) - 1):
                if segments_intersect(pts[i], pts[i + 1], gate_line[0], gate_line[1]):
                    if pts[i + 1][1] > pts[i][1]:
                        in_count += 1
                    else:
                        out_count += 1
            if any(point_in_polygon(p, roi_poly) for p in pts):
                roi_intrusions += 1

        # 5) MOTA / MOTP / IDSW / FM 로그 분석 (실제 미검출/FP 포함 시퀀스)
        gt_log: list[dict[int, tuple[float, float]]] = []
        pred_log: list[dict[int, tuple[float, float]]] = []
        for fr in mot_frames:
            gt_log.append({gt["track_id"]: tuple(gt["center"]) for gt in fr["gt_tracks"]})
            pmap: dict[int, tuple[float, float]] = {}
            for det_i, det in enumerate(fr["detections"]):
                cx = 0.5 * (det["box"][0] + det["box"][2])
                cy = 0.5 * (det["box"][1] + det["box"][3])
                gid = det["gt_id"]
                if gid == -1:
                    pmap[900 + det_i] = (cx, cy)
                elif gid == 2 and fr["frame_idx"] >= 15:
                    pmap[99] = (cx, cy)  # 가려짐 이후 IDSW 발생 모사
                else:
                    pmap[gid * 10] = (cx, cy)
            pred_log.append(pmap)
        mot = evaluate_mot_log(gt_log, pred_log)

        # 6) PIL 궤적 시각화 저장
        img_path = OUTPUT_DIR / "ch02_tracks_roi.png"
        _render_trajectory_grid(frames[-1], trajectories, gate_line, roi_poly, img_path)

    return {
        "mode": "expert",
        "bhattacharyya_same": round(bhatt_same, 4),
        "bhattacharyya_other": round(bhatt_other, 4),
        "in_gate_accepted": bool(in_gate_d2 <= cfg.mahal_threshold_sq),
        "out_gate_rejected": bool(out_gate_d2 > cfg.mahal_threshold_sq),
        "line_in_count": in_count,
        "line_out_count": out_count,
        "roi_intrusions": roi_intrusions,
        "mota": mot.mota,
        "motp": mot.motp,
        "idsw": mot.idsw,
        "fragmentations": mot.fragmentations,
        "fp": mot.fp,
        "fn": mot.fn,
        "multithread": thread_stats,
        "output_image": str(img_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch02 Expert Report", run_expert())

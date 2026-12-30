"""Ch02 Expert: 마할라노비스 게이팅, Ray-Casting ROI 침입 감지 및 MOTA/MOTP/IDSW/FM 분석."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from pydantic import BaseModel, Field

from shared.env_config import measure_latency, print_report, seed_everything


class RoiEvalConfig(BaseModel):
    """외관 게이팅, ROI 및 MOTA 평가 설정."""

    mahal_threshold_sq: float = Field(default=9.488, gt=0.0)  # chi2(df=4, p=0.95)
    bins: int = Field(default=8, ge=4, le=32)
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


def run_expert(config: RoiEvalConfig | None = None) -> dict:
    cfg = config or RoiEvalConfig()
    seed_everything(cfg.seed)

    with measure_latency("ch02_appearance_roi_mota") as timer:
        # 1) 컬러 히스토그램 외관 유사도 (Bhattacharyya coefficient)
        p_same1 = np.clip(np.random.normal([210, 60, 40], 12, (24, 24, 3)), 0, 255)
        p_same2 = np.clip(np.random.normal([206, 63, 44], 12, (24, 24, 3)), 0, 255)
        p_other = np.clip(np.random.normal([40, 180, 210], 12, (24, 24, 3)), 0, 255)
        h1, h2, h3 = color_histogram(p_same1, cfg.bins), color_histogram(p_same2, cfg.bins), color_histogram(p_other, cfg.bins)
        bhatt_same = float(np.sum(np.sqrt(h1 * h2)))
        bhatt_other = float(np.sum(np.sqrt(h1 * h3)))

        # 2) 마할라노비스 게이팅
        cov = np.diag([4.0, 4.0, 16.0, 16.0])
        in_gate_d2 = mahalanobis_sq(np.array([1.5, -1.0, 2.0, 1.0]), cov)
        out_gate_d2 = mahalanobis_sq(np.array([8.0, 7.0, 10.0, -5.0]), cov)

        # 3) CCW 가상선 카운팅 & Ray-Casting ROI 침입 감지
        gate_line = ((0.0, 50.0), (100.0, 50.0))
        roi_poly = [(30.0, 30.0), (70.0, 30.0), (70.0, 70.0), (30.0, 70.0)]
        tracks = [
            [(20.0, 20.0), (20.0, 65.0)],
            [(50.0, 15.0), (50.0, 60.0)],
            [(55.0, 80.0), (55.0, 40.0)],
            [(85.0, 10.0), (85.0, 25.0)],
        ]
        in_count = out_count = roi_intrusions = 0
        for p1, p2 in tracks:
            if segments_intersect(p1, p2, gate_line[0], gate_line[1]):
                if p2[1] > p1[1]:
                    in_count += 1
                else:
                    out_count += 1
            if point_in_polygon(p2, roi_poly):
                roi_intrusions += 1

        # 4) MOTA / MOTP / IDSW / FM 로그 분석
        gt_log = [
            {1: (10, 10), 2: (50, 50)},
            {1: (12, 11), 2: (52, 51)},
            {1: (14, 12), 2: (54, 52)},
            {1: (16, 13), 2: (56, 53)},
            {1: (18, 14), 2: (58, 54)},
        ]
        pred_log = [
            {10: (10.5, 10.2), 20: (50.3, 49.7)},
            {10: (12.4, 11.1), 20: (52.5, 51.2)},
            {10: (14.2, 12.1)},  # id 2 잠시 미검출(fragmentation 유발)
            {10: (16.3, 13.4), 99: (56.2, 53.1)},  # id 2 복귀 시 IDSW(20->99)
            {10: (18.1, 14.2), 99: (58.0, 54.4), 77: (90.0, 90.0)},  # FP 1건
        ]
        mot = evaluate_mot_log(gt_log, pred_log)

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
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch02 Expert Report", run_expert())

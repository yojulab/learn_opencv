"""Ch03 Step 03: CCW 선분 교차 가상선 카운팅 & Ray-Casting 다각형 ROI 침입 감지.

기능 목적:
    1) 객체의 연속 프레임 이동 궤적 선분과 가상 카운팅 라인의 교차 여부를
       CCW(Counter-Clockwise) 외적 부호 판정으로 계산하여 IN/OUT 방향별 통행량을 집계합니다.
    2) Ray-Casting(반직선 교차 홀짝 판정) 알고리즘으로 객체 중심점이 다각형 위험 구역(ROI)
       내부에 침입한 프레임 수와 체류 구간을 정밀 탐지합니다.

핵심 수식/원리:
    1. CCW 2D 외적(Signed Area):
       ccw(A, B, C) = (C_y - A_y)(B_x - A_x) - (B_y - A_y)(C_x - A_x)
       두 선분 P1P2와 Q1Q2가 교차하려면:
       ccw(P1, Q1, Q2)*ccw(P2, Q1, Q2) < 0  AND  ccw(P1, P2, Q1)*ccw(P1, P2, Q2) < 0
    2. Ray-Casting Point-in-Polygon:
       점 (x, y)에서 +x 방향으로 수평 반직선을 쏘아 다각형 변과 교차하는 횟수가
       홀수(True)면 내부, 짝수(False)면 외부로 판정합니다.

기존 파일과의 연결점:
    - `01_beginner.py`의 `ccw()`, `segments_intersect()` 기초 선분 교차를 다각형 ROI와 방향 판정까지 확장합니다.
    - `02_expert.py`의 `point_in_polygon()` 및 궤적 기반 라인/ROI 통계 로직을 독립 검증합니다.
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


def ccw(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
    """세 점 A, B, C의 회전 방향(반시계 > 0, 시계 < 0, 일직선 == 0)을 반환합니다."""
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(
    p1: tuple[float, float],
    p2: tuple[float, float],
    q1: tuple[float, float],
    q2: tuple[float, float],
) -> bool:
    """외적 부호 곱이 음수(양측 분리)인 조건으로 두 선분의 교차 여부를 판정합니다."""
    cond_p = ccw(p1, q1, q2) * ccw(p2, q1, q2) < 0.0
    cond_q = ccw(p1, p2, q1) * ccw(p1, p2, q2) < 0.0
    return cond_p and cond_q


def point_in_polygon(pt: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    """Ray-Casting 반직선 교차 홀짝 판정으로 점의 다각형 ROI 내부 여부를 반환합니다."""
    x, y = pt
    inside = False
    n = len(polygon)
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        # 수평선(y)이 변의 양 끝점 y좌표 사이에 걸칠 때만 +x 방향 교차 좌표를 계산
        if (yi > y) != (yj > y):
            x_intersect = (xj - xi) * (y - yi) / ((yj - yi) + 1e-12) + xi
            if x < x_intersect:
                inside = not inside
        j = i
    return inside


def run_step() -> dict:
    """컨베이어 궤적에서 CCW 가상선 IN/OUT 통과 및 다각형 ROI 침입·체류 통계를 산출합니다."""
    seed_everything(42)
    mot_data = load_mot_detections_and_gt()
    gate_line = (
        (float(mot_data["virtual_line"][0][0]), float(mot_data["virtual_line"][0][1])),
        (float(mot_data["virtual_line"][1][0]), float(mot_data["virtual_line"][1][1])),
    )
    roi_poly = [(float(p[0]), float(p[1])) for p in mot_data["roi_polygon"]]

    with measure_latency("step03_ccw_line_and_polygon_roi") as timer:
        # [1단계] 프레임 시퀀스로부터 Track ID별 중심점 궤적 수집
        trajectories: dict[int, list[tuple[float, float]]] = {}
        for fr in mot_data["frames"]:
            for gt in fr["gt_tracks"]:
                tid = int(gt["track_id"])
                trajectories.setdefault(tid, []).append((float(gt["center"][0]), float(gt["center"][1])))

        # [2단계] CCW 선분 교차로 가상 라인(y=48) IN/OUT 방향별 통과 이벤트 기록
        in_count = 0
        out_count = 0
        crossing_events: list[dict] = []
        for tid, pts in sorted(trajectories.items()):
            for t in range(len(pts) - 1):
                if segments_intersect(pts[t], pts[t + 1], gate_line[0], gate_line[1]):
                    direction = "IN" if pts[t + 1][1] > pts[t][1] else "OUT"
                    if direction == "IN":
                        in_count += 1
                    else:
                        out_count += 1
                    crossing_events.append({"track_id": tid, "frame_transition": [t, t + 1], "direction": direction})

        # [3단계] Ray-Casting으로 다각형 ROI([24,24]~[72,72]) 침입 Track 및 체류 프레임 집계
        roi_dwell_frames_by_track: dict[str, int] = {}
        roi_intruding_track_ids: list[int] = []
        for tid, pts in sorted(trajectories.items()):
            dwell = sum(1 for pt in pts if point_in_polygon(pt, roi_poly))
            roi_dwell_frames_by_track[f"track_{tid}"] = dwell
            if dwell > 0:
                roi_intruding_track_ids.append(tid)

        # [4단계] 가상선·다각형 ROI·트랙 궤적 오버레이 및 IN/OUT·체류 프레임 시각화
        frames = load_conveyor_mot_frames()["frames"]
        scale = 2
        pil_roi = Image.fromarray(frames[-1]).resize(
            (frames.shape[2] * scale, frames.shape[1] * scale), Image.Resampling.BILINEAR
        )
        draw = ImageDraw.Draw(pil_roi)
        draw.polygon([(p[0] * scale, p[1] * scale) for p in roi_poly], outline=(60, 210, 255), width=2)
        draw.line(
            [(gate_line[0][0] * scale, gate_line[0][1] * scale), (gate_line[1][0] * scale, gate_line[1][1] * scale)],
            fill=(255, 220, 40),
            width=2,
        )
        traj_colors = {1: (255, 90, 90), 2: (60, 225, 110), 3: (110, 165, 255)}
        for tid, pts in sorted(trajectories.items()):
            if len(pts) >= 2:
                draw.line([(x * scale, y * scale) for x, y in pts], fill=traj_colors.get(tid, (220, 220, 220)), width=2)

        out_path = plot_and_show_panels(
            [
                {"title": "Trajectories & ROI/Line", "image": np.asarray(pil_roi, dtype=np.uint8)},
                {"title": "Line IN vs OUT", "y": [float(in_count), float(out_count)], "x": ["IN", "OUT"], "kind": "bar"},
                {
                    "title": "ROI Dwell Frames",
                    "y": [float(v) for v in roi_dwell_frames_by_track.values()],
                    "x": list(roi_dwell_frames_by_track.keys()),
                    "kind": "bar",
                },
            ],
            "ch06_step03_ccw_roi.png",
            suptitle="Ch06 Step03: CCW Line Crossing & Polygon ROI",
        )

    return {
        "step": "step03",
        "feature": "ccw_line_and_polygon_roi",
        "virtual_line": [list(gate_line[0]), list(gate_line[1])],
        "roi_polygon": [list(p) for p in roi_poly],
        "line_in_count": in_count,
        "line_out_count": out_count,
        "total_line_crossings": in_count + out_count,
        "crossing_events": crossing_events,
        "roi_intruding_track_ids": roi_intruding_track_ids,
        "roi_intrusion_count": len(roi_intruding_track_ids),
        "roi_dwell_frames_by_track": roi_dwell_frames_by_track,
        "visual_output": str(out_path.relative_to(_REPO_ROOT)),
        "elapsed_ms": timer["elapsed_ms"],
    }


if __name__ == "__main__":
    print_report("Ch03 Step03: CCW Line & Polygon ROI", run_step())

"""L3-03: 모션 면적 임계값 기반 이벤트 클립 MP4 + 스냅샷 PNG + JSON 로그 녹화기."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.video_io import open_video_capture, open_video_writer, read_video_meta
from shared.viewer import show_image


def main() -> None:
    parser = argparse.ArgumentParser(description="모션 면적 임계값 기반 이벤트 레코더")
    parser.add_argument("--source", type=str, default=None, help="입력 비디오 경로")
    parser.add_argument(
        "--area-threshold",
        type=int,
        default=1200,
        help="모션 감지 최소 전경 픽셀 면적",
    )
    parser.add_argument(
        "--min-contour-area", type=int, default=120, help="노이즈 제외 개별 컨투어 최소 면적"
    )
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    samples_dir = ensure_samples()
    src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
    out_dir = get_output_dir("ch06")
    clip_path = out_dir / "L3_03_motion_event_clip.mp4"
    snap_path = out_dir / "L3_03_motion_peak_snapshot.png"
    log_path = out_dir / "L3_03_motion_events.json"

    # MOG2 배경 차분기: detectShadows=True로 그림자(127)와 실제 전경(255)을 구분합니다.
    bg_sub = cv2.createBackgroundSubtractorMOG2(history=25, varThreshold=25.0, detectShadows=True)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    events: list[dict[str, object]] = []
    peak_area = -1
    peak_frame: np.ndarray | None = None
    recorded_frames = 0

    with open_video_capture(src_path) as cap:
        meta = read_video_meta(cap, source=src_path)
        with open_video_writer(clip_path, meta.fps, (meta.width, meta.height)) as writer:
            idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                fg_raw = bg_sub.apply(frame)
                # 그림자(127)를 제외하고 순수 전경(255)만 남긴 뒤 Opening/Closing으로 정제합니다.
                fg_bin = np.where(fg_raw == 255, 255, 0).astype(np.uint8)
                fg_clean = cv2.morphologyEx(fg_bin, cv2.MORPH_OPEN, kernel)
                fg_clean = cv2.morphologyEx(fg_clean, cv2.MORPH_CLOSE, kernel)

                contours, _ = cv2.findContours(fg_clean, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                boxes = []
                total_area = 0
                for cnt in contours:
                    area = cv2.contourArea(cnt)
                    if area < args.min_contour_area:
                        continue
                    total_area += int(area)
                    boxes.append(list(cv2.boundingRect(cnt)))

                # MOG2 초기 배경 학습 안정화를 위해 첫 2프레임은 이벤트 판정에서 제외합니다.
                is_event = idx >= 2 and total_area >= args.area_threshold
                if is_event:
                    annotated = frame.copy()
                    for x, y, w, h in boxes:
                        cv2.rectangle(annotated, (x, y), (x + w, y + h), (40, 230, 80), 2)
                    annotated = draw_korean_text(
                        annotated,
                        f"EVENT F:{idx:02d} | area={total_area}px",
                        pos=(10, 10),
                        font_size=16,
                    )
                    writer.write(annotated)
                    recorded_frames += 1
                    events.append(
                        {
                            "frame_index": idx,
                            "timestamp_sec": round(idx / meta.fps, 3),
                            "motion_area_px": total_area,
                            "boxes_xywh": boxes,
                        }
                    )
                    if total_area > peak_area:
                        peak_area = total_area
                        peak_frame = annotated.copy()
                idx += 1

    # 임계값이 매우 높아 이벤트가 0건인 경우 첫 프레임으로 안내 스냅샷을 생성합니다.
    if peak_frame is None:
        with open_video_capture(src_path) as cap:
            ret, fallback = cap.read()
            if ret:
                peak_frame = draw_korean_text(
                    fallback, "감지된 모션 이벤트 없음", pos=(10, 10), font_size=16
                )

    if peak_frame is not None:
        show_image(
            "ch06_L3_03_motion_peak",
            peak_frame,
            save_path=snap_path,
            view_mode=args.view_mode,
        )

    # JSON 로그: 이벤트 감지 임계값, 녹화 프레임 수, 최대 모션 면적(px), 프레임별 상세 박스
    payload = {
        "source": str(src_path),
        "area_threshold": args.area_threshold,
        "recorded_event_frames": recorded_frames,
        "peak_motion_area_px": max(0, peak_area),
        "clip_path": str(clip_path),
        "snapshot_path": str(snap_path),
        "events": events,
    }
    log_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[L3-03] 모션 이벤트 프레임: {recorded_frames}장 (peak={max(0, peak_area)}px)")
    print(f"[L3-03] 클립 MP4: {clip_path}")
    print(f"[L3-03] 스냅샷 PNG: {snap_path}")
    print(f"[L3-03] 로그 JSON: {log_path}")


if __name__ == "__main__":
    main()

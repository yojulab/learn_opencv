# %% [markdown]
# # L1-04: 비디오 루프 Head(`imshow+q`) vs Headless(MP4 저장 + 진행률 로그)
#
# GUI가 있는 로컬 환경에서는 실시간 창(`q` 종료)으로 확인하고,
# 서버·CI·Docker Headless 환경에서는 블로킹 없이 MP4 인코딩과 로그로 안전하게 처리합니다.

# %%
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.video_io import open_video_capture, open_video_writer, read_video_meta
from shared.viewer import resolve_view_mode, show_image

# %%
parser = argparse.ArgumentParser(description="Head vs Headless 비디오 처리 루프")
parser.add_argument("--source", type=str, default=None, help="입력 비디오 경로")
parser.add_argument("--max-frames", type=int, default=45, help="처리할 최대 프레임 수")
parser.add_argument("--log-every", type=int, default=15, help="진행률 로그 출력 주기")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
out_dir = get_output_dir("ch06")
out_video = out_dir / "L1_04_processed_loop.mp4"
# resolve_view_mode(): X11 서버 응답까지 확인해 실제 실행 가능한 모드를 반환합니다.
effective_mode = resolve_view_mode(args.view_mode)

print(f"[L1-04] 실행 모드: {effective_mode} (요청={args.view_mode or 'auto'})")
processed = 0
last_frame = None
t0 = time.perf_counter()

with open_video_capture(src_path) as cap:
    meta = read_video_meta(cap, source=src_path)
    total_target = min(max(1, args.max_frames), max(1, meta.frame_count))
    with open_video_writer(out_video, meta.fps, (meta.width, meta.height)) as writer:
        while processed < total_target:
            ret, frame = cap.read()
            if not ret:
                break
            annotated = draw_korean_text(
                frame,
                f"[{effective_mode.upper()}] {processed + 1}/{total_target}",
                pos=(10, 10),
                font_size=16,
            )
            writer.write(annotated)
            last_frame = annotated
            processed += 1

            # 주기적 진행률 로그 (Headless/CI 환경에서 처리 상태 모니터링용)
            if (
                processed == 1
                or processed % max(1, args.log_every) == 0
                or processed == total_target
            ):
                pct = (processed / total_target) * 100.0
                print(f"[L1-04] 진행률: {processed}/{total_target} ({pct:.1f}%)")

            if effective_mode == "head":
                try:
                    cv2.imshow("L1_04_video_loop", annotated)
                    # & 0xFF로 64비트 OS 키코드 상위 비트를 제거하고 'q' 입력 시 종료합니다.
                    if (cv2.waitKey(15) & 0xFF) == ord("q"):
                        print("[L1-04] 사용자 'q' 입력으로 조기 종료")
                        break
                except cv2.error:
                    # 실행 중 HighGUI 오류가 나면 headless 모드로 안전 전환합니다.
                    effective_mode = "headless"

if effective_mode == "head":
    try:
        cv2.destroyAllWindows()
    except cv2.error:
        pass

elapsed = time.perf_counter() - t0
if last_frame is not None:
    snap_path = show_image(
        "ch06_L1_04_last_frame",
        last_frame,
        save_path=out_dir / "L1_04_last_frame.png",
        view_mode="headless",
    )
    print(f"[L1-04] 완료: {processed} frames in {elapsed:.3f}s -> {out_video}")
    print(f"[L1-04] 마지막 프레임 스냅샷: {snap_path}")

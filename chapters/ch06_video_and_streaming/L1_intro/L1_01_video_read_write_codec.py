# %% [markdown]
# # L1-01: 비디오 읽기·쓰기 및 코덱 메타데이터 확인
#
# `conveyor_3s.mp4`의 해상도·FPS·총 프레임 수를 `shared.video_io`로 안전하게 조회하고,
# `VideoWriter`로 MP4 복사본을 생성한 뒤 대표 프레임을 시각화합니다.

# %%
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.video_io import open_video_capture, open_video_writer, read_video_meta
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="비디오 읽기·쓰기 및 코덱 메타데이터 확인")
parser.add_argument("--source", type=str, default=None, help="입력 비디오 파일 경로")
parser.add_argument("--codec", type=str, default="mp4v", help="FourCC 코덱 (예: mp4v, avc1)")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
out_dir = get_output_dir("ch06")
copy_path = out_dir / "L1_01_copied_conveyor.mp4"
meta_path = out_dir / "L1_01_video_meta.json"

written_frames = 0
preview_frame = None

# with 문으로 VideoCapture/VideoWriter의 release() 호출을 보장해 파일 손상을 막습니다.
with open_video_capture(src_path) as cap:
    meta = read_video_meta(cap, source=src_path)
    # VideoWriter 프레임 크기는 반드시 (width, height) 순서이며 실제 frame과 같아야 합니다.
    with open_video_writer(
        copy_path,
        meta.fps,
        (meta.width, meta.height),
        codec=args.codec,
    ) as writer:
        while True:
            # cap.read() 반환값: (성공 여부 bool, (H, W, 3) uint8 BGR 프레임)
            ret, frame = cap.read()
            if not ret:
                break
            if preview_frame is None:
                preview_frame = frame.copy()
            writer.write(frame)
            written_frames += 1

# %%
# 메타 JSON: 원본 비디오 정보(source_meta), 사용 코덱, 기록 프레임 수, 출력 파일 크기
summary = {
    "source_meta": asdict(meta),
    "codec": args.codec,
    "copied_path": str(copy_path),
    "written_frames": written_frames,
    "file_size_bytes": copy_path.stat().st_size if copy_path.exists() else 0,
}
meta_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

# %%
if preview_frame is not None:
    overlay = draw_korean_text(
        preview_frame,
        f"해상도 {meta.width}x{meta.height} | {meta.fps:.1f} FPS | {written_frames} 프레임",
        pos=(12, 12),
        font_size=16,
    )
    img_path = show_image(
        "ch06_L1_01_video_codec",
        overlay,
        save_path=out_dir / "L1_01_preview.png",
        view_mode=args.view_mode,
    )
    print(f"[L1-01] 메타 저장: {meta_path}")
    print(f"[L1-01] 복사 MP4: {copy_path} ({written_frames} frames, codec={args.codec})")
    print(f"[L1-01] 미리보기: {img_path}")
else:
    raise RuntimeError(f"프레임을 읽지 못했습니다: {src_path}")

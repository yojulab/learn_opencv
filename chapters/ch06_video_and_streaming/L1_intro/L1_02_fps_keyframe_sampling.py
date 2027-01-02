# %% [markdown]
# # L1-02: FPS 기반 키프레임 샘플링 및 썸네일 그리드
#
# 영상의 모든 프레임을 저장하는 대신 일정 간격(interval)으로 대표 키프레임을 추출하여
# 2x2 썸네일 비교 그리드로 시각화하고 추출 타임라인 JSON을 기록합니다.

# %%
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.video_io import open_video_capture, read_video_meta
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="FPS 기반 키프레임 샘플링")
parser.add_argument("--source", type=str, default=None, help="입력 비디오 경로")
parser.add_argument("--step", type=int, default=12, help="샘플링 프레임 간격")
parser.add_argument("--max-keys", type=int, default=4, help="추출할 최대 키프레임 수")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
src_path = Path(args.source) if args.source else samples_dir / "conveyor_3s.mp4"
out_dir = get_output_dir("ch06")
key_dir = out_dir / "L1_02_keyframes"
key_dir.mkdir(parents=True, exist_ok=True)

# 0 나눗셈이나 무한 루프를 방지하기 위해 step과 max_keys는 최소 1로 보정합니다.
step = max(1, int(args.step))
max_keys = max(1, int(args.max_keys))

keyframes = []
titles = []
records = []

with open_video_capture(src_path) as cap:
    meta = read_video_meta(cap, source=src_path)
    idx = 0
    while len(keyframes) < max_keys:
        ret, frame = cap.read()
        if not ret:
            break
        if idx % step == 0:
            # 프레임 번호를 FPS로 나눠 초 단위 타임스탬프를 계산합니다.
            ts_sec = idx / meta.fps
            keyframes.append(frame.copy())
            titles.append(f"Frame {idx:02d} ({ts_sec:.2f}s)")
            records.append({"frame_index": idx, "timestamp_sec": round(ts_sec, 3)})
        idx += 1

# %%
grid = make_grid_2x2(keyframes[:4], titles=titles[:4], tile_size=(360, 240))
grid_path = show_image(
    "ch06_L1_02_keyframe_grid",
    grid,
    save_path=out_dir / "L1_02_keyframe_grid.png",
    view_mode=args.view_mode,
)

# 리포트 JSON: 원본 영상 FPS, 샘플링 간격, 추출 프레임 인덱스/타임스탬프 목록
report = {
    "source": str(src_path),
    "fps": meta.fps,
    "step": step,
    "sampled_count": len(records),
    "keyframes": records,
    "grid_path": str(grid_path),
}
report_path = out_dir / "L1_02_keyframes.json"
report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

print(f"[L1-02] 키프레임 {len(records)}장 샘플링 완료 (step={step})")
print(f"[L1-02] 그리드: {grid_path}")
print(f"[L1-02] 리포트: {report_path}")

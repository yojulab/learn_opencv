# %% [markdown]
# # L1_05. ROI 지정 비교: Head 마우스 `selectROI` vs Headless JSON 템플릿
#
# 로컬 GUI 환경에서는 `cv2.selectROI()`로 마우스 드래그 ROI를 직접 선택할 수 있지만,
# Docker/CI/배치 서버에서는 블로킹을 피하기 위해 JSON 템플릿 좌표를 로드해야 합니다.

# %%
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text, make_side_by_side
from shared.viewer import has_gui_display, resolve_view_mode, show_image

# %%
parser = argparse.ArgumentParser(description="Head selectROI vs Headless JSON ROI 로드")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
parser.add_argument("--interactive", action="store_true", help="GUI 환경에서 selectROI 창을 실행")
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch02")

img = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

tpl = json.loads((samples_dir / "roi_templates.json").read_text(encoding="utf-8"))
default_roi = tpl["rois"][0]

# %%
effective = resolve_view_mode(args.view_mode)
if args.interactive and effective == "head" and has_gui_display():
    x, y, w, h = cv2.selectROI("Select ROI (ENTER to confirm)", img, showCrosshair=True)
    cv2.destroyAllWindows()
    source_label = "Head selectROI"
    if w == 0 or h == 0:
        x, y, w, h = default_roi["xywh"]
        source_label = "JSON fallback"
else:
    x, y, w, h = default_roi["xywh"]
    source_label = f"Headless JSON ({default_roi['name']})"

crop = img[y : y + h, x : x + w].copy()
vis = img.copy()
cv2.rectangle(vis, (x, y), (x + w, y + h), (60, 235, 130), 3)
vis = draw_korean_text(vis, source_label, pos=(12, 12), font_size=17)

print(f"ROI source={source_label}, xywh=({x}, {y}, {w}, {h}), crop={crop.shape}")

# %%
panel = make_side_by_side(
    vis,
    crop,
    titles=(source_label, f"크롭 결과 {w}x{h}"),
    tile_size=(420, 320),
)
saved = show_image(
    "ch02_l1_05_roi_mouse_vs_config",
    panel,
    save_path=out_dir / "L1_05_roi_mouse_vs_config.png",
    view_mode=args.view_mode,
)
print(f"Saved: {saved}")

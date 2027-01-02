# %% [markdown]
# # L1_03. Head 환경 GUI 윈도우 패턴 (`namedWindow` / `moveWindow` / `imshow` / `waitKey`)
#
# 로컬 데스크톱·X11·WSLg처럼 GUI 디스플레이가 활성화된 환경에서는 `cv2.namedWindow`로
# 창 크기를 조절하고 `cv2.moveWindow`로 위치를 지정해 출력합니다.
# 디스플레이가 없는 Headless 환경에서는 `has_gui_display()` 가드가 크래시를 방지하고
# 자동으로 `show_image()` 파일 저장 경로로 안전하게 폴백합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

# 스크립트(.py)와 노트북(.ipynb) 모두에서 저장소 루트를 찾아 sys.path에 등록합니다.
_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text
from shared.viewer import has_gui_display, resolve_view_mode, show_image

# %%
parser = argparse.ArgumentParser(description="Head 모드 GUI 윈도우 제어 및 Headless 안전 폴백")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
# GUI 창이 열렸을 때 자동 닫힘까지 대기할 시간(ms). 0이면 무한 대기하므로 최소 1ms를 보장합니다.
parser.add_argument("--wait-ms", type=int, default=400)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch01")
out_path = out_dir / "L1_03_imshow_head_window.png"

# cv2.imread() 결과: (H, W, 3) uint8 BGR 이미지
img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"), cv2.IMREAD_COLOR)
if img is None:
    raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")

# %%
# resolve_view_mode()는 X11 서버 프로브까지 수행해 실제 실행 가능한 모드를 돌려줍니다.
effective_mode = resolve_view_mode(args.view_mode)
annotated = draw_korean_text(
    img,
    f"요청={args.view_mode or 'auto'} / 실제={effective_mode}",
    pos=(12, 12),
    font_size=18,
)
# 어떤 환경에서도 결과 이미지를 확인할 수 있도록 먼저 파일로 저장합니다.
cv2.imwrite(str(out_path), annotated)

if effective_mode == "head" and has_gui_display():
    win_name = "ch01_l1_03_head_window"
    try:
        # WINDOW_NORMAL: 창 크기를 마우스/코드로 자유롭게 조절할 수 있게 합니다.
        cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win_name, 640, 480)
        cv2.moveWindow(win_name, 100, 80)
        cv2.imshow(win_name, annotated)
        # & 0xFF: 64비트 OS에서 상위 비트를 제거해 순수 ASCII 키 코드만 추출합니다.
        key = cv2.waitKey(max(1, args.wait_ms)) & 0xFF
        print(f"Head 윈도우 표시 완료 (key={key})")
    finally:
        # 예외가 발생해도 열린 창 리소스를 반드시 정리합니다.
        cv2.destroyAllWindows()
else:
    print("GUI 디스플레이 없음 또는 headless 요청 -> show_image 안전 폴백 사용")
    show_image(
        "ch01_l1_03_imshow_head_window",
        annotated,
        save_path=out_path,
        view_mode="headless",
    )

print(f"Saved: {out_path}")

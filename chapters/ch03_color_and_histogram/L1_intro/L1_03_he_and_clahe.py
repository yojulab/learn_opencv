# %% [markdown]
# # L1_03. 전역 히스토그램 평활화(HE) vs CLAHE 비교
# 전역 `cv2.equalizeHist`의 과포화 문제와 국소 적응 `cv2.createCLAHE`의 대비 개선 효과를 비교합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="Global HE vs CLAHE 비교")
# clipLimit: 타일 내 히스토그램 높이 상한. 너무 크면 노이즈가 증폭됩니다.
parser.add_argument("--clip-limit", type=float, default=2.5, help="CLAHE clipLimit")
# tileGridSize: 이미지를 분할할 격자 크기 (예: 8 -> 8x8 타일별 국소 보정)
parser.add_argument("--tile-size", type=int, default=8, help="CLAHE tileGridSize 한 변")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"))
if img is None:
    raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")
# equalizeHist와 CLAHE는 모두 단일 채널 8비트(uint8, (H, W)) 이미지를 입력으로 받습니다.
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# 전역 평활화(Global HE): 이미지 전체 분포를 한 번에 펼쳐 역광 영역이 과포화되기 쉽습니다.
global_he = cv2.equalizeHist(gray)

# 국소 적응 평활화(CLAHE) - 약한 보정(1.5)과 지정 파라미터 2종 비교
clahe_mild = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(args.tile_size, args.tile_size))
clahe_main = cv2.createCLAHE(
    clipLimit=args.clip_limit,
    tileGridSize=(args.tile_size, args.tile_size),
)
res_mild = clahe_mild.apply(gray)
res_main = clahe_main.apply(gray)

# %%
for label, arr in [
    ("원본 Gray", gray),
    ("Global HE", global_he),
    ("CLAHE (clip=1.5)", res_mild),
    (f"CLAHE (clip={args.clip_limit})", res_main),
]:
    # >=250 비율: 하이라이트(백색 포화)로 정보가 날아간 픽셀 비율(%)
    clipped_hi = float(np.mean(arr >= 250) * 100.0)
    print(
        f"[L1_03] {label:18s}: mean={arr.mean():6.2f}, "
        f"std={arr.std():5.2f}, >=250={clipped_hi:4.2f}%"
    )

# %%
grid = make_grid_2x2(
    [gray, global_he, res_mild, res_main],
    titles=[
        f"원본 Gray (std={gray.std():.1f})",
        f"Global HE (std={global_he.std():.1f})",
        f"CLAHE clip=1.5 (std={res_mild.std():.1f})",
        f"CLAHE clip={args.clip_limit} (std={res_main.std():.1f})",
    ],
)
out_dir = get_output_dir("ch03")
out_path = show_image(
    "L1_03_he_and_clahe",
    grid,
    save_path=out_dir / "l1_03_he_vs_clahe_grid.png",
    view_mode=args.view_mode,
)
print(f"저장 완료: {out_path}")

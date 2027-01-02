# %% [markdown]
# # L1_04. Headless `cv2.imwrite` + Matplotlib `Agg` 저장 패턴
#
# Docker·원격 SSH·CI 환경에서는 `matplotlib.use("Agg")` 비대화형 백엔드와
# `cv2.imwrite()`를 조합해 `BGR`→`RGB` 비교 리포트를 파일로 생성합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import matplotlib

# pyplot을 임포트하기 전에 반드시 "Agg"(비대화형 파일 렌더링 백엔드)를 지정해야 합니다.
matplotlib.use("Agg")
import matplotlib.pyplot as plt

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import bgr_to_rgb
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="Headless imwrite 및 Matplotlib Agg 시각화")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

samples_dir = ensure_samples()
out_dir = get_output_dir("ch01")
# OpenCV imread()는 BGR 채널 순서, (H, W, 3), uint8 배열을 반환합니다.
bgr = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if bgr is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
# Matplotlib은 RGB 채널 순서를 가정하므로 BGR -> RGB 변환이 필수입니다.
rgb = bgr_to_rgb(bgr)
raw_out = out_dir / "L1_04_imwrite_direct.png"
# cv2.imwrite()는 BGR 배열을 그대로 기대하므로 변환 없이 바로 저장합니다.
cv2.imwrite(str(raw_out), bgr)

fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.2), dpi=120)
# 왼쪽(오답 예시): BGR을 그대로 넣으면 빨강과 파랑 채널이 뒤바뀌어 보입니다.
axes[0].imshow(bgr)
axes[0].set_title("Wrong: BGR shown directly")
axes[0].axis("off")

# 오른쪽(정답 예시): RGB로 변환 후 출력하면 원본과 동일한 색상이 표시됩니다.
axes[1].imshow(rgb)
axes[1].set_title("Correct: BGR -> RGB")
axes[1].axis("off")

fig.tight_layout()
plot_path = out_dir / "L1_04_matplotlib_agg_bgr_vs_rgb.png"
fig.savefig(plot_path, bbox_inches="tight")
# 메모리 누수를 방지하기 위해 Figure를 반드시 닫습니다.
plt.close(fig)

# %%
# 저장된 비교 차트를 다시 읽어 통합 뷰어(head/headless)로 표시·확인합니다.
rendered = cv2.imread(str(plot_path), cv2.IMREAD_COLOR)
if rendered is not None:
    show_image(
        "ch01_l1_04_headless_matplotlib",
        rendered,
        save_path=plot_path,
        view_mode=args.view_mode,
    )
print(f"Direct imwrite saved: {raw_out}")
print(f"Matplotlib Agg plot saved: {plot_path}")

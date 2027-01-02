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
bgr = cv2.imread(str(samples_dir / "reference_clean_part.png"), cv2.IMREAD_COLOR)
if bgr is None:
    raise FileNotFoundError("reference_clean_part.png 로드 실패")

# %%
rgb = bgr_to_rgb(bgr)
raw_out = out_dir / "L1_04_imwrite_direct.png"
cv2.imwrite(str(raw_out), bgr)

fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.2), dpi=120)
axes[0].imshow(bgr)
axes[0].set_title("Wrong: BGR shown directly")
axes[0].axis("off")

axes[1].imshow(rgb)
axes[1].set_title("Correct: BGR -> RGB")
axes[1].axis("off")

fig.tight_layout()
plot_path = out_dir / "L1_04_matplotlib_agg_bgr_vs_rgb.png"
fig.savefig(plot_path, bbox_inches="tight")
plt.close(fig)

# %%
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

# %% [markdown]
# # L1_02. 채널별 히스토그램 계산 및 시각화
# `cv2.calcHist`로 BGR 채널과 그레이스케일 분포를 계산하고 Matplotlib `Agg` 백엔드로 저장합니다.

# %%
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import matplotlib

# Headless/Docker 환경에서도 파일 저장이 가능하도록 pyplot 임포트 전에 Agg 백엔드를 설정합니다.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import bgr_to_rgb
from shared.viewer import show_image

# %%
parser = argparse.ArgumentParser(description="BGR/Gray 히스토그램 계산 및 저장")
parser.add_argument("--bins", type=int, default=256, help="히스토그램 구간(bin) 개수")
parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
args = parser.parse_known_args()[0]

# %%
samples_dir = ensure_samples()
img = cv2.imread(str(samples_dir / "lowlight_backlit_part.png"))
if img is None:
    raise FileNotFoundError("lowlight_backlit_part.png 로드 실패")
# 단일 명암 분포 확인을 위해 BGR(H, W, 3) -> Gray(H, W) 변환
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# cv2.calcHist([이미지], [채널인덱스], 마스크, [빈 개수], [값 범위]) -> (bins, 1) float32
# ranges=[0, 256]의 상한 256은 미포함이므로 uint8 0~255 전체가 집계됩니다.
channel_specs = [("B", 0, "tab:blue"), ("G", 1, "tab:green"), ("R", 2, "tab:red")]
hists: dict[str, np.ndarray] = {}
for name, ch_idx, _ in channel_specs:
    hists[name] = cv2.calcHist([img], [ch_idx], None, [args.bins], [0, 256]).ravel()
gray_hist = cv2.calcHist([gray], [0], None, [args.bins], [0, 256]).ravel()

print(f"[L1_02] bins={args.bins}, gray mean={gray.mean():.2f}, p05={np.percentile(gray, 5):.1f}, "
      f"p95={np.percentile(gray, 95):.1f}")
for name, hist in hists.items():
    peak_bin = int(np.argmax(hist))
    print(f"  {name} 채널 최빈 bin={peak_bin} (count={int(hist[peak_bin])})")

# %%
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), dpi=130)
# Matplotlib은 RGB 채널 순서를 사용하므로 bgr_to_rgb() 변환이 필수입니다.
axes[0].imshow(bgr_to_rgb(img))
axes[0].set_title("Input: lowlight_backlit_part.png")
axes[0].axis("off")

xs = np.linspace(0, 255, args.bins)
for name, _, color in channel_specs:
    axes[1].plot(xs, hists[name], color=color, linewidth=1.4, label=f"{name} channel")
axes[1].plot(xs, gray_hist, color="black", linestyle="--", linewidth=1.2, label="Grayscale")
axes[1].set_title("BGR & Grayscale Histogram (cv2.calcHist)")
axes[1].set_xlabel("Pixel Intensity (0-255)")
axes[1].set_ylabel("Pixel Count")
axes[1].set_xlim(0, 255)
axes[1].grid(alpha=0.3)
axes[1].legend(loc="upper right")
fig.tight_layout()

out_dir = get_output_dir("ch03")
plot_path = out_dir / "l1_02_histogram_plot.png"
fig.savefig(plot_path)
plt.close(fig)

# %%
saved_vis = cv2.imread(str(plot_path))
if saved_vis is not None:
    show_image(
        "L1_02_histogram_calc_plot",
        saved_vis,
        save_path=plot_path,
        view_mode=args.view_mode,
    )
print(f"저장 완료: {plot_path}")

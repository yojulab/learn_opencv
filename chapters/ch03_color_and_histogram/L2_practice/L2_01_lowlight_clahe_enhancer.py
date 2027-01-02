"""L2_01. 저조도·역광 영상 LAB L-채널 CLAHE 보정기.

컬러 왜곡을 최소화하기 위해 BGR 이미지를 LAB 공간으로 변환한 뒤
L(명도) 채널에만 CLAHE를 적용하고 전/후 지표와 비교 패널을 저장합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import matplotlib

# 비대화형(Agg) 백엔드로 설정해 서버/Docker에서도 차트 PNG를 안전하게 저장합니다.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_side_by_side
from shared.viewer import show_image


def enhance_lab_clahe(
    img_bgr: np.ndarray,
    clip_limit: float = 2.5,
    tile_size: int = 8,
) -> np.ndarray:
    """LAB L 채널에만 CLAHE를 적용해 색조(A, B)를 유지하면서 국소 명암비를 개선합니다."""
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_size, tile_size))
    l_enh = clahe.apply(l_ch)
    merged = cv2.merge([l_enh, a_ch, b_ch])
    return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)


def brightness_stats(img_bgr: np.ndarray) -> dict[str, float]:
    """그레이스케일 기준 밝기 평균·표준편차(대비) 및 하위/상위 5% 분위수를 계산합니다."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    return {
        "mean": round(float(gray.mean()), 2),
        "std": round(float(gray.std()), 2),
        "p05": round(float(np.percentile(gray, 5)), 2),
        "p95": round(float(np.percentile(gray, 95)), 2),
    }


def save_l_histogram_comparison(
    before_bgr: np.ndarray,
    after_bgr: np.ndarray,
    out_path: Path,
) -> None:
    """보정 전/후 LAB L 채널(0번 인덱스) 히스토그램 비교 차트를 저장합니다."""
    l_before = cv2.cvtColor(before_bgr, cv2.COLOR_BGR2LAB)[:, :, 0]
    l_after = cv2.cvtColor(after_bgr, cv2.COLOR_BGR2LAB)[:, :, 0]
    h_before = cv2.calcHist([l_before], [0], None, [256], [0, 256]).ravel()
    h_after = cv2.calcHist([l_after], [0], None, [256], [0, 256]).ravel()

    fig, ax = plt.subplots(figsize=(7.5, 3.6), dpi=130)
    ax.plot(h_before, color="#64748b", linewidth=1.4, label="Before L")
    ax.plot(h_after, color="#0284c7", linewidth=1.6, label="After CLAHE L")
    ax.set_title("LAB L-Channel Histogram Comparison")
    ax.set_xlabel("L Intensity (0-255)")
    ax.set_ylabel("Pixel Count")
    ax.set_xlim(0, 255)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LAB L-채널 CLAHE 저조도 보정기")
    parser.add_argument("--input", type=str, default="", help="입력 이미지 경로(미지정 시 샘플 사용)")
    parser.add_argument("--clip-limit", type=float, default=2.5, help="CLAHE clipLimit")
    parser.add_argument("--tile-size", type=int, default=8, help="CLAHE tileGridSize 한 변")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    return parser.parse_known_args()[0]


def main() -> None:
    args = parse_args()
    samples_dir = ensure_samples()
    in_path = Path(args.input) if args.input else samples_dir / "lowlight_backlit_part.png"
    img = cv2.imread(str(in_path))
    if img is None:
        raise FileNotFoundError(f"입력 이미지를 찾을 수 없습니다: {in_path}")

    enhanced = enhance_lab_clahe(img, clip_limit=args.clip_limit, tile_size=args.tile_size)
    before_stats = brightness_stats(img)
    after_stats = brightness_stats(enhanced)

    out_dir = get_output_dir("ch03")
    panel = make_side_by_side(
        img,
        enhanced,
        titles=(
            f"Before (mean={before_stats['mean']}, std={before_stats['std']})",
            f"LAB-CLAHE (mean={after_stats['mean']}, std={after_stats['std']})",
        ),
    )
    panel_path = show_image(
        "L2_01_lowlight_clahe_panel",
        panel,
        save_path=out_dir / "l2_01_lowlight_clahe_panel.png",
        view_mode=args.view_mode,
    )
    hist_path = out_dir / "l2_01_l_histogram.png"
    save_l_histogram_comparison(img, enhanced, hist_path)

    # JSON 지표: 보정 전/후 밝기 통계(mean, std, p05, p95)와 산출물 경로
    metrics = {
        "input": str(in_path),
        "clip_limit": args.clip_limit,
        "tile_size": args.tile_size,
        "before": before_stats,
        "after": after_stats,
        "panel_path": str(panel_path),
        "hist_path": str(hist_path),
    }
    json_path = out_dir / "l2_01_metrics.json"
    json_path.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

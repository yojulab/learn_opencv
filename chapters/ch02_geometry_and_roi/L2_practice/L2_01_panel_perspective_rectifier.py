"""L2_01. 기울어진 계기판(tilted_panel.png) 정면 투시 보정기.

`panel_corners.json` 좌표를 기반으로 출력 폭/높이를 자동 계산해 정면 게이지 이미지를 복원하고,
원본과 보정본의 전/후 비교 패널 및 메타데이터 JSON을 저장합니다.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ensure_samples, get_output_dir
from shared.grid_utils import make_side_by_side
from shared.viewer import show_image


def compute_target_size(pts: np.ndarray) -> tuple[int, int]:
    """TL, TR, BR, BL 4개 꼭짓점의 상/하단 폭과 좌/우측 높이 최댓값으로 출력 크기를 구합니다."""
    tl, tr, br, bl = pts
    width_top = float(np.linalg.norm(tr - tl))
    width_bot = float(np.linalg.norm(br - bl))
    height_left = float(np.linalg.norm(bl - tl))
    height_right = float(np.linalg.norm(br - tr))
    return int(round(max(width_top, width_bot))), int(round(max(height_left, height_right)))


def main() -> None:
    parser = argparse.ArgumentParser(description="계기판 투시 보정 및 전/후 비교 패널 생성")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    args = parser.parse_known_args()[0]

    samples_dir = ensure_samples()
    out_dir = get_output_dir("ch02")
    meta = json.loads((samples_dir / "panel_corners.json").read_text(encoding="utf-8"))
    img = cv2.imread(str(samples_dir / meta["image"]), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"이미지를 읽지 못했습니다: {meta['image']}")

    # OpenCV 투시 변환 함수는 float32 dtype의 (4, 2) 좌표 배열을 요구합니다.
    src_pts = np.float32(meta["corners_tl_tr_br_bl"])
    out_w, out_h = compute_target_size(src_pts)
    dst_pts = np.float32([[0, 0], [out_w - 1, 0], [out_w - 1, out_h - 1], [0, out_h - 1]])

    # 3x3 호모그래피 행렬 계산 및 정면 평면 복원
    h_mat = cv2.getPerspectiveTransform(src_pts, dst_pts)
    rectified = cv2.warpPerspective(img, h_mat, (out_w, out_h))

    vis_src = img.copy()
    poly = src_pts.astype(np.int32).reshape((-1, 1, 2))
    cv2.polylines(vis_src, [poly], True, (0, 220, 255), 3)
    for pt in src_pts:
        cv2.circle(vis_src, (int(pt[0]), int(pt[1])), 6, (50, 70, 255), -1)

    # 정면 보정 단품 PNG와 좌우 비교 패널 PNG를 모두 저장합니다.
    rect_path = out_dir / "L2_01_rectified_panel.png"
    cv2.imwrite(str(rect_path), rectified)

    panel = make_side_by_side(
        vis_src,
        rectified,
        titles=("원본 (기울어진 패널)", f"정면 보정 ({out_w}x{out_h})"),
        tile_size=(480, 340),
    )
    panel_path = show_image(
        "ch02_l2_01_panel_rectifier",
        panel,
        save_path=out_dir / "L2_01_rectified_before_after.png",
        view_mode=args.view_mode,
    )

    # JSON 리포트: 원본 파일명, 계산된 출력 해상도, 입력 꼭짓점, 3x3 호모그래피 행렬
    report = {
        "source_image": meta["image"],
        "output_size": {"width": out_w, "height": out_h},
        "corners_tl_tr_br_bl": meta["corners_tl_tr_br_bl"],
        "homography": np.round(h_mat, 6).tolist(),
    }
    json_path = out_dir / "L2_01_rectifier_report.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Rectified gauge saved: {rect_path} ({out_w}x{out_h})")
    print(f"Before/After panel saved: {panel_path}")
    print(f"Report saved: {json_path}")


if __name__ == "__main__":
    main()

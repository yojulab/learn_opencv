"""L2_02. JSON 템플릿 기반 멀티 ROI 일괄 크로퍼 & 컨택트 시트 생성기.

`roi_templates.json`의 좌표 목록을 읽어 각 ROI를 경계 안전하게 크롭·저장하고,
2x2 컨택트 시트 이미지와 JSON 요약 리포트를 출력합니다.
"""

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
from shared.grid_utils import make_grid_2x2
from shared.viewer import show_image


def clamp_roi(xywh: list[int], img_w: int, img_h: int) -> tuple[int, int, int, int]:
    """ROI [x, y, w, h]가 이미지 경계 밖으로 벗어나거나 크기 0이 되지 않도록 보정합니다."""
    x, y, w, h = xywh
    x0 = max(0, min(int(x), img_w - 1))
    y0 = max(0, min(int(y), img_h - 1))
    x1 = max(x0 + 1, min(int(x + w), img_w))
    y1 = max(y0 + 1, min(int(y + h), img_h))
    return x0, y0, x1 - x0, y1 - y0


def main() -> None:
    parser = argparse.ArgumentParser(description="멀티 ROI 일괄 크롭 및 컨택트 시트 생성")
    parser.add_argument("--view-mode", choices=["auto", "head", "headless"], default=None)
    args = parser.parse_known_args()[0]

    samples_dir = ensure_samples()
    out_dir = get_output_dir("ch02")
    roi_out_dir = out_dir / "rois"
    roi_out_dir.mkdir(parents=True, exist_ok=True)

    tpl = json.loads((samples_dir / "roi_templates.json").read_text(encoding="utf-8"))
    img = cv2.imread(str(samples_dir / tpl["image"]), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"이미지를 읽지 못했습니다: {tpl['image']}")
    # img.shape는 (H, W, C) 순서이므로 앞 두 값만 언패킹합니다.
    img_h, img_w = img.shape[:2]

    crops = []
    titles = []
    manifest = []
    for entry in tpl["rois"]:
        name = entry["name"]
        x, y, w, h = clamp_roi(entry["xywh"], img_w, img_h)
        # 슬라이싱은 [y:y+h, x:x+w] 순서이며 .copy()로 독립된 크롭 배열을 만듭니다.
        crop = img[y : y + h, x : x + w].copy()
        crop_path = roi_out_dir / f"{name}.png"
        cv2.imwrite(str(crop_path), crop)

        crops.append(crop)
        titles.append(f"{name} ({w}x{h})")
        # axis=(0, 1): 높이·너비 축에 대해 평균을 구해 채널별 [B, G, R] 평균값을 기록합니다.
        manifest.append(
            {
                "name": name,
                "xywh": [x, y, w, h],
                "mean_bgr": [round(float(v), 2) for v in crop.mean(axis=(0, 1))],
                "saved_path": str(crop_path.relative_to(REPO_ROOT)),
            }
        )

    sheet = make_grid_2x2(crops, titles=titles, tile_size=(300, 300))
    sheet_path = show_image(
        "ch02_l2_02_roi_contact_sheet",
        sheet,
        save_path=out_dir / "L2_02_roi_contact_sheet.png",
        view_mode=args.view_mode,
    )

    # 매니페스트 JSON: 원본 파일명과 각 크롭 ROI의 좌표, 평균 BGR, 저장 경로
    json_path = out_dir / "L2_02_roi_manifest.json"
    json_path.write_text(
        json.dumps({"source_image": tpl["image"], "rois": manifest}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Cropped {len(manifest)} ROIs into: {roi_out_dir}")
    print(f"Contact sheet saved: {sheet_path}")
    print(f"Manifest saved: {json_path}")


if __name__ == "__main__":
    main()

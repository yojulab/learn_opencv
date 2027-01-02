# %% [markdown]
# # L1-04: COCO ↔ YOLO 바운딩 박스 좌표 변환
#
# 픽셀 좌상단 기준 COCO 포맷 `[x, y, w, h]`와 정규화 중심점 기준 YOLO 포맷
# `[cx, cy, w, h]` 간의 왕복(roundtrip) 변환 함수를 구현하고 검증합니다.

# %%
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ANNOTATIONS_DIR, ensure_samples, get_output_dir


# %%
def coco_to_yolo_bbox(
    bbox_xywh: Sequence[float],
    img_w: int | float,
    img_h: int | float,
) -> tuple[float, float, float, float]:
    """COCO `[x_min, y_min, w, h]` 픽셀 좌표를 YOLO 정규화 `[cx, cy, w, h]`로 변환합니다."""
    x, y, w, h = (float(v) for v in bbox_xywh)
    iw, ih = float(img_w), float(img_h)
    if iw <= 0 or ih <= 0:
        raise ValueError(f"이미지 크기는 양수여야 합니다: width={img_w}, height={img_h}")
    cx = (x + w / 2.0) / iw
    cy = (y + h / 2.0) / ih
    return (cx, cy, w / iw, h / ih)


def yolo_to_coco_bbox(
    bbox_cxcywh: Sequence[float],
    img_w: int | float,
    img_h: int | float,
) -> tuple[float, float, float, float]:
    """YOLO 정규화 `[cx, cy, w, h]` 좌표를 COCO `[x_min, y_min, w, h]` 픽셀 좌표로 변환합니다."""
    cx, cy, nw, nh = (float(v) for v in bbox_cxcywh)
    iw, ih = float(img_w), float(img_h)
    if iw <= 0 or ih <= 0:
        raise ValueError(f"이미지 크기는 양수여야 합니다: width={img_w}, height={img_h}")
    w = nw * iw
    h = nh * ih
    x = cx * iw - w / 2.0
    y = cy * ih - h / 2.0
    return (x, y, w, h)


# %%
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="COCO <-> YOLO 바운딩 박스 좌표 변환 검증")
    parser.add_argument("--coco-json", type=str, default=None, help="COCO JSON 경로")
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    ensure_samples()
    coco_path = Path(args.coco_json) if args.coco_json else ANNOTATIONS_DIR / "coco_instances.json"
    out_dir = get_output_dir("ch07")

    data = json.loads(coco_path.read_text(encoding="utf-8"))
    img_map = {img["id"]: img for img in data["images"]}
    results = []
    max_err = 0.0

    for ann in data["annotations"]:
        meta = img_map[ann["image_id"]]
        bbox = ann["bbox"]
        yolo = coco_to_yolo_bbox(bbox, meta["width"], meta["height"])
        restored = yolo_to_coco_bbox(yolo, meta["width"], meta["height"])
        err = max(abs(a - b) for a, b in zip(bbox, restored, strict=True))
        max_err = max(max_err, err)
        results.append(
            {
                "ann_id": ann["id"],
                "coco_xywh": bbox,
                "yolo_cxcywh": [round(v, 6) for v in yolo],
                "roundtrip_err": round(err, 8),
            }
        )

    out_json = out_dir / "L1_04_bbox_convert_check.json"
    out_json.write_text(
        json.dumps({"max_roundtrip_err": max_err, "items": results}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[L1-04] {len(results)}개 박스 왕복 변환 완료 (max_err={max_err:.8f}) -> {out_json}")

"""L2-01: Albumentations 2.x COCO 바운딩 박스 동기 증강 파이프라인 & Contact Sheet."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import albumentations as A
import cv2
import numpy as np

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ANNOTATIONS_DIR, BATCH_PARTS_DIR, ensure_samples, get_output_dir, set_seed
from shared.grid_utils import draw_korean_text, make_grid_2x2
from shared.viewer import show_image

CLASS_COLORS_BGR = {
    1: (60, 60, 235),
    2: (60, 200, 75),
    3: (30, 195, 245),
}


def build_bbox_pipeline(min_visibility: float = 0.3) -> A.Compose:
    """Albumentations 2.x 호환 COCO 바운딩 박스 동기 증강 파이프라인."""
    return A.Compose(
        [
            A.HorizontalFlip(p=0.5),
            A.Affine(scale=(0.82, 1.15), translate_percent=(-0.08, 0.08), rotate=(-20, 20), p=0.9),
            A.RandomBrightnessContrast(brightness_limit=0.25, contrast_limit=0.25, p=0.8),
            A.GaussianBlur(blur_limit=(3, 5), p=0.35),
        ],
        bbox_params=A.BboxParams(
            format="coco",
            label_fields=["category_ids"],
            min_visibility=min_visibility,
        ),
    )


def draw_coco_boxes(
    bgr: np.ndarray,
    bboxes: list[list[float]] | list[tuple[float, ...]],
    category_ids: list[int],
    cat_names: dict[int, str],
) -> np.ndarray:
    canvas = bgr.copy()
    for bbox, cid in zip(bboxes, category_ids, strict=True):
        x, y, w, h = (int(round(v)) for v in bbox)
        color = CLASS_COLORS_BGR.get(int(cid), (220, 220, 220))
        cv2.rectangle(canvas, (x, y), (x + w, y + h), color, 2)
        canvas = draw_korean_text(
            canvas,
            cat_names.get(int(cid), str(cid)),
            pos=(max(2, x), max(2, y - 20)),
            font_size=13,
            bg_bgr=color,
        )
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser(description="Albumentations 2.x COCO 박스 동기 증강 파이프라인")
    parser.add_argument("--seed", type=int, default=42, help="난수 시드")
    parser.add_argument("--min-visibility", type=float, default=0.3, help="박스 최소 가시성 비율")
    parser.add_argument("--samples", type=int, default=4, help="생성할 증강 샘플 수")
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    set_seed(args.seed)
    ensure_samples()
    out_dir = get_output_dir("ch07")

    coco = json.loads((ANNOTATIONS_DIR / "coco_instances.json").read_text(encoding="utf-8"))
    cat_names = {c["id"]: c["name"] for c in coco["categories"]}
    img_meta = coco["images"][0]
    anns = [a for a in coco["annotations"] if a["image_id"] == img_meta["id"]]

    bgr = cv2.imread(str(BATCH_PARTS_DIR / img_meta["file_name"]))
    if bgr is None:
        raise FileNotFoundError(f"이미지 없음: {img_meta['file_name']}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    bboxes = [a["bbox"] for a in anns]
    category_ids = [a["category_id"] for a in anns]

    pipeline = build_bbox_pipeline(min_visibility=args.min_visibility)
    tiles = []
    titles = []
    manifest = []

    for i in range(max(1, args.samples)):
        res = pipeline(image=rgb, bboxes=bboxes, category_ids=category_ids)
        aug_bgr = cv2.cvtColor(res["image"], cv2.COLOR_RGB2BGR)
        aug_boxes = [list(b) for b in res["bboxes"]]
        aug_cids = [int(c) for c in res["category_ids"]]
        if i < 4:
            tiles.append(draw_coco_boxes(aug_bgr, aug_boxes, aug_cids, cat_names))
            titles.append(f"Aug #{i + 1} (boxes={len(aug_boxes)})")
        manifest.append(
            {
                "sample_index": i + 1,
                "kept_boxes": len(aug_boxes),
                "dropped_boxes": len(bboxes) - len(aug_boxes),
                "category_ids": aug_cids,
            }
        )

    sheet = make_grid_2x2(tiles, titles=titles, tile_size=(380, 285))
    sheet_path = show_image(
        "ch07_L2_01_bbox_contact_sheet",
        sheet,
        save_path=out_dir / "L2_01_bbox_contact_sheet.png",
        view_mode=args.view_mode,
    )
    meta_path = out_dir / "L2_01_bbox_aug_manifest.json"
    meta_path.write_text(
        json.dumps(
            {
                "albumentations_version": A.__version__,
                "min_visibility": args.min_visibility,
                "source_image": img_meta["file_name"],
                "original_box_count": len(bboxes),
                "samples": manifest,
                "contact_sheet": str(sheet_path),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"[L2-01] Contact Sheet 저장: {sheet_path}")
    print(f"[L2-01] 매니페스트 저장: {meta_path}")


if __name__ == "__main__":
    main()

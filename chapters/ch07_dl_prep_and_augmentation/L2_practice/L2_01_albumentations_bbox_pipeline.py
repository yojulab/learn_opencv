"""L2-01: AlbumentationsX COCO 바운딩 박스 동기 증강 파이프라인 & Contact Sheet."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# AlbumentationsX(pip install albumentationsx)도 네임스페이스는 `albumentations`입니다.
import albumentations as A
import cv2
import numpy as np

# 현재 파일 기준으로 pyproject.toml이 있는 저장소 루트를 찾아 sys.path에 추가합니다.
_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ANNOTATIONS_DIR, BATCH_PARTS_DIR, ensure_samples, get_output_dir, set_seed
from shared.grid_utils import draw_korean_text, make_grid_2x2
from shared.viewer import show_image

# 클래스 ID별 시각화 색상 (OpenCV 표준인 BGR 튜플, uint8 0~255 범위)
CLASS_COLORS_BGR = {
    1: (60, 60, 235),
    2: (60, 200, 75),
    3: (30, 195, 245),
}


def build_bbox_pipeline(min_visibility: float = 0.3) -> A.Compose:
    """AlbumentationsX 2.7.7 호환 COCO 바운딩 박스 동기 증강 파이프라인."""
    return A.Compose(
        [
            # 기하 변환: 이미지와 함께 BBox 좌표도 자동 동기 변환됩니다.
            A.HorizontalFlip(p=0.5),
            A.Affine(
                scale=(0.82, 1.15),
                translate_percent=(-0.08, 0.08),
                rotate=(-20, 20),
                p=0.9,
            ),
            # 광학 변환: BBox 위치는 바뀌지 않고 픽셀 밝기/대비·선명도만 변화합니다.
            A.RandomBrightnessContrast(
                brightness_range=(-0.25, 0.25),
                contrast_range=(-0.25, 0.25),
                p=0.8,
            ),
            A.GaussianBlur(blur_range=(3, 5), p=0.35),
        ],
        bbox_params=A.BboxParams(
            # AlbumentationsX 2.7.7에서는 `format` 대신 `coord_format` 인자를 사용합니다.
            coord_format="coco",
            # 각 박스와 1:1 매칭되는 클래스 라벨 필드명을 지정해 박스가 제거될 때 함께 제거합니다.
            label_fields=["category_ids"],
            # 변환 후 원본 면적 대비 남은 비율이 이 값 미만인 박스는 노이즈 라벨로 보고 제외합니다.
            min_visibility=min_visibility,
        ),
    )


def draw_coco_boxes(
    bgr: np.ndarray,
    bboxes: list[list[float]] | list[tuple[float, ...]],
    category_ids: list[int],
    cat_names: dict[int, str],
) -> np.ndarray:
    """BGR (H, W, 3) 이미지 위에 COCO [x, y, w, h] 박스와 한글 클래스명을 그립니다."""
    # 원본 배열 오염을 막기 위해 copy()로 작업용 캔버스를 만듭니다.
    canvas = bgr.copy()
    for bbox, cid in zip(bboxes, category_ids, strict=True):
        # OpenCV 그리기 함수는 정수 픽셀 좌표를 요구하므로 반올림 후 int 변환합니다.
        x, y, w, h = (int(round(v)) for v in bbox)
        color = CLASS_COLORS_BGR.get(int(cid), (220, 220, 220))
        cv2.rectangle(canvas, (x, y), (x + w, y + h), color, 2)
        # cv2.putText()는 한글이 깨지므로 Pillow 기반 draw_korean_text()를 사용합니다.
        canvas = draw_korean_text(
            canvas,
            cat_names.get(int(cid), str(cid)),
            pos=(max(2, x), max(2, y - 20)),
            font_size=13,
            bg_bgr=color,
        )
    return canvas


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AlbumentationsX COCO 박스 동기 증강 파이프라인"
    )
    parser.add_argument("--seed", type=int, default=42, help="난수 시드")
    parser.add_argument("--min-visibility", type=float, default=0.3, help="박스 최소 가시성 비율")
    parser.add_argument("--samples", type=int, default=4, help="생성할 증강 샘플 수")
    # auto(X11 감지), head(GUI 창), headless(파일 저장 전용)
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    # 재현 가능한 샘플 생성을 위해 시드 고정 및 합성 데이터 존재 여부 확인
    set_seed(args.seed)
    ensure_samples()
    out_dir = get_output_dir("ch07")

    # COCO 어노테이션 JSON 로드 (박스 형식: 절대 픽셀 [x_min, y_min, width, height])
    coco = json.loads((ANNOTATIONS_DIR / "coco_instances.json").read_text(encoding="utf-8"))
    cat_names = {c["id"]: c["name"] for c in coco["categories"]}
    img_meta = coco["images"][0]
    anns = [a for a in coco["annotations"] if a["image_id"] == img_meta["id"]]

    # OpenCV imread() 결과: (H, W, 3) uint8 BGR 배열
    bgr = cv2.imread(str(BATCH_PARTS_DIR / img_meta["file_name"]))
    if bgr is None:
        raise FileNotFoundError(f"이미지 없음: {img_meta['file_name']}")
    # AlbumentationsX 입력 규칙에 맞춰 BGR -> RGB 채널 변환
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    # AlbumentationsX는 bboxes를 (N, 4) float32 np.ndarray로 요구합니다.
    bboxes = (
        np.asarray([a["bbox"] for a in anns], dtype=np.float32)
        if anns
        else np.empty((0, 4), dtype=np.float32)
    )
    category_ids = [a["category_id"] for a in anns]

    pipeline = build_bbox_pipeline(min_visibility=args.min_visibility)
    tiles = []
    titles = []
    manifest = []

    for i in range(max(1, args.samples)):
        # 이미지와 박스·라벨을 동시에 전달해 좌표 정합성을 유지한 채 증강합니다.
        res = pipeline(image=rgb, bboxes=bboxes, category_ids=category_ids)
        # 시각화와 OpenCV 저장을 위해 RGB -> BGR로 되돌립니다.
        aug_bgr = cv2.cvtColor(res["image"], cv2.COLOR_RGB2BGR)
        aug_boxes = [list(b) for b in res["bboxes"]]
        aug_cids = [int(c) for c in res["category_ids"]]
        if i < 4:
            tiles.append(draw_coco_boxes(aug_bgr, aug_boxes, aug_cids, cat_names))
            titles.append(f"Aug #{i + 1} (boxes={len(aug_boxes)})")
        # 증강 후 유지/탈락한 박스 수와 클래스 ID를 기록해 라벨 손실 여부를 추적합니다.
        manifest.append(
            {
                "sample_index": i + 1,
                "kept_boxes": len(aug_boxes),
                "dropped_boxes": len(bboxes) - len(aug_boxes),
                "category_ids": aug_cids,
            }
        )

    # 최대 4장의 증강 결과를 2x2 Contact Sheet PNG로 저장·표시합니다.
    sheet = make_grid_2x2(tiles, titles=titles, tile_size=(380, 285))
    sheet_path = show_image(
        "ch07_L2_01_bbox_contact_sheet",
        sheet,
        save_path=out_dir / "L2_01_bbox_contact_sheet.png",
        view_mode=args.view_mode,
    )
    # 매니페스트 JSON: 라이브러리 버전, 최소 가시성 기준, 샘플별 박스 유지/탈락 통계 저장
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

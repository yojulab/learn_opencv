# %% [markdown]
# # L1-05: 바운딩 박스·클래스 라벨·반투명 마스크 오버레이 시각화
#
# COCO 어노테이션 박스와 반투명 세그멘테이션 마스크를 원본 부품 이미지 위에 합성해
# 라벨링 품질을 직관적으로 검수할 수 있는 오버레이 이미지를 생성합니다.

# %%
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

from shared.config import ANNOTATIONS_DIR, BATCH_PARTS_DIR, ensure_samples, get_output_dir
from shared.grid_utils import draw_korean_text, make_side_by_side
from shared.viewer import show_image

# 클래스 ID별 색상 (OpenCV 표준 BGR 튜플)
CLASS_COLORS_BGR = {
    1: (60, 60, 235),   # red_cap
    2: (60, 200, 75),   # green_cap
    3: (30, 195, 245),  # defect
}

# %%
parser = argparse.ArgumentParser(description="바운딩 박스 및 반투명 마스크 오버레이 시각화")
parser.add_argument("--image-id", type=int, default=1, help="시각화할 COCO image_id")
parser.add_argument("--alpha", type=float, default=0.35, help="반투명 마스크 투명도")
parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
args = parser.parse_known_args()[0]

# %%
ensure_samples()
out_dir = get_output_dir("ch07")
coco = json.loads((ANNOTATIONS_DIR / "coco_instances.json").read_text(encoding="utf-8"))
cat_names = {c["id"]: c["name"] for c in coco["categories"]}
img_meta = next((im for im in coco["images"] if im["id"] == args.image_id), coco["images"][0])
anns = [a for a in coco["annotations"] if a["image_id"] == img_meta["id"]]

img_path = BATCH_PARTS_DIR / img_meta["file_name"]
bgr = cv2.imread(str(img_path))
if bgr is None:
    raise FileNotFoundError(f"이미지를 읽을 수 없습니다: {img_path}")

# %%
# 반투명 채움 마스크용 레이어와 최종 출력 캔버스를 분리해 원본 오염을 막습니다.
mask_layer = bgr.copy()
viz = bgr.copy()

for ann in anns:
    cid = ann["category_id"]
    color = CLASS_COLORS_BGR.get(cid, (220, 220, 220))
    x, y, w, h = (int(round(v)) for v in ann["bbox"])
    # thickness=-1: 사각형 내부를 채워 반투명 마스크 영역을 만듭니다.
    cv2.rectangle(mask_layer, (x, y), (x + w, y + h), color, -1)

# addWeighted: alpha * mask_layer + (1 - alpha) * viz 합성
viz = cv2.addWeighted(mask_layer, float(args.alpha), viz, 1.0 - float(args.alpha), 0.0)

for ann in anns:
    cid = ann["category_id"]
    color = CLASS_COLORS_BGR.get(cid, (220, 220, 220))
    label = f"{cat_names.get(cid, str(cid))} ({int(ann['bbox'][2])}x{int(ann['bbox'][3])})"
    x, y, w, h = (int(round(v)) for v in ann["bbox"])
    cv2.rectangle(viz, (x, y), (x + w, y + h), color, 2)
    viz = draw_korean_text(
        viz,
        label,
        pos=(max(2, x), max(2, y - 24)),
        font_size=14,
        bg_bgr=color,
    )

# %%
panel = make_side_by_side(
    bgr,
    viz,
    titles=(f"원본: {img_meta['file_name']}", f"오버레이 ({len(anns)}개 객체, alpha={args.alpha})"),
    tile_size=(420, 315),
)
out_path = show_image(
    "ch07_L1_05_bbox_mask_overlay",
    panel,
    save_path=out_dir / "L1_05_bbox_mask_overlay.png",
    view_mode=args.view_mode,
)
print(f"[L1-05] 오버레이 저장 완료 ({len(anns)}개 박스): {out_path}")

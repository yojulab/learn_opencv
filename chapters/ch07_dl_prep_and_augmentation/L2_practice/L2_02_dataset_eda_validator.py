"""L2-02: COCO/YOLO 데이터셋 품질(EDA) 진단기 — 누락 라벨·초소형·범위 이탈·클래스 불균형."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

_START = Path(globals()["__file__"]).resolve().parent if "__file__" in globals() else Path.cwd()
REPO_ROOT = next((p for p in (_START, *_START.parents) if (p / "pyproject.toml").exists()), _START)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import ANNOTATIONS_DIR, BATCH_PARTS_DIR, ensure_samples, get_output_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="COCO/YOLO 데이터셋 EDA 품질 진단기")
    parser.add_argument("--coco-json", type=str, default=None, help="COCO JSON 경로")
    parser.add_argument("--yolo-dir", type=str, default=None, help="YOLO TXT 디렉터리 경로")
    parser.add_argument("--tiny-px", type=float, default=10.0, help="초소형 박스 판정 임계값(px)")
    parser.add_argument("--view-mode", choices=("auto", "head", "headless"), default=None)
    args = parser.parse_known_args()[0]

    ensure_samples()
    coco_path = Path(args.coco_json) if args.coco_json else ANNOTATIONS_DIR / "coco_instances.json"
    yolo_dir = Path(args.yolo_dir) if args.yolo_dir else ANNOTATIONS_DIR / "yolo"
    out_dir = get_output_dir("ch07")

    coco = json.loads(coco_path.read_text(encoding="utf-8"))
    cat_names = {c["id"]: c["name"] for c in coco["categories"]}
    img_map = {im["id"]: im for im in coco["images"]}

    # 1) COCO 어노테이션 누락 이미지 및 YOLO 대응 .txt 라벨 파일 누락 점검
    annotated_img_ids = {a["image_id"] for a in coco["annotations"]}
    missing_coco_labels = [
        im["file_name"] for im in coco["images"] if im["id"] not in annotated_img_ids
    ]
    missing_yolo_files = []
    for im in coco["images"]:
        stem = Path(im["file_name"]).stem
        if not (yolo_dir / f"{stem}.txt").exists():
            missing_yolo_files.append(im["file_name"])

    tiny_boxes = []
    oob_boxes = []
    class_counts: Counter[str] = Counter()

    # 2) 모든 COCO 박스([x, y, w, h] 픽셀 절대 좌표)의 초소형/경계 이탈(OOB) 검사
    for ann in coco["annotations"]:
        im = img_map[ann["image_id"]]
        iw, ih = float(im["width"]), float(im["height"])
        x, y, w, h = (float(v) for v in ann["bbox"])
        cname = cat_names.get(ann["category_id"], str(ann["category_id"]))
        class_counts[cname] += 1

        if w < args.tiny_px or h < args.tiny_px:
            tiny_boxes.append(
                {
                    "ann_id": ann["id"],
                    "file_name": im["file_name"],
                    "bbox": ann["bbox"],
                    "category": cname,
                }
            )
        if x < 0 or y < 0 or (x + w) > iw or (y + h) > ih:
            oob_boxes.append(
                {
                    "ann_id": ann["id"],
                    "file_name": im["file_name"],
                    "bbox": ann["bbox"],
                    "image_size": [im["width"], im["height"]],
                    "category": cname,
                }
            )

    # 3) 클래스 불균형 비율(최다 클래스 수 / 최소 클래스 수) 및 누락 이미지 파일 점검
    counts = list(class_counts.values())
    imbalance_ratio = round(max(counts) / max(1, min(counts)), 2) if counts else 0.0
    missing_images = [
        im["file_name"] for im in coco["images"] if not (BATCH_PARTS_DIR / im["file_name"]).exists()
    ]

    # 리포트 JSON: 누락/초소형/범위이탈/클래스 분포·불균형 요약 지표
    report = {
        "coco_json": str(coco_path),
        "yolo_dir": str(yolo_dir),
        "total_images": len(coco["images"]),
        "total_annotations": len(coco["annotations"]),
        "missing_image_files": missing_images,
        "missing_coco_labels": missing_coco_labels,
        "missing_yolo_labels": missing_yolo_files,
        "tiny_boxes": tiny_boxes,
        "out_of_bounds_boxes": oob_boxes,
        "class_distribution": dict(class_counts),
        "class_imbalance_ratio": imbalance_ratio,
    }

    json_path = out_dir / "L2_02_eda_report.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        "# 데이터셋 EDA 품질 진단 리포트",
        "",
        f"- 총 이미지 수: **{report['total_images']}**",
        f"- 총 어노테이션 수: **{report['total_annotations']}**",
        f"- COCO 라벨 누락 이미지: **{len(missing_coco_labels)}건** ({missing_coco_labels})",
        f"- YOLO 라벨 파일 누락: **{len(missing_yolo_files)}건** ({missing_yolo_files})",
        f"- 초소형 박스 (<{args.tiny_px:.0f}px): **{len(tiny_boxes)}건**",
        f"- 범위 이탈(OOB) 박스: **{len(oob_boxes)}건**",
        f"- 클래스 불균형 비율(max/min): **{imbalance_ratio}**",
        "",
        "## 클래스 분포",
        "",
        "| 클래스 | 박스 수 |",
        "| :--- | ---: |",
    ]
    for cname, cnt in class_counts.items():
        md_lines.append(f"| `{cname}` | {cnt} |")
    md_path = out_dir / "L2_02_eda_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(f"[L2-02] EDA JSON 저장: {json_path}")
    print(f"[L2-02] EDA Markdown 저장: {md_path}")
    print(
        f"[L2-02] 요약: missing_coco={len(missing_coco_labels)}, "
        f"missing_yolo={len(missing_yolo_files)}, tiny={len(tiny_boxes)}, "
        f"oob={len(oob_boxes)}, imbalance={imbalance_ratio}"
    )


if __name__ == "__main__":
    main()

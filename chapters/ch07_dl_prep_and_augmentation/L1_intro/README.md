> 상위 허브: [ch07_dl_prep_and_augmentation](../README.md)

# Chapter 07 · L1_intro: 딥러닝 전처리 기초 실습

Jupytext `# %%` 셀 기반으로 작성된 5개의 기초 실습을 통해 텐서 정규화, YOLO Letterbox 패딩 및 역변환, AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`) 기본 증강, COCO↔YOLO 박스 변환, 라벨 오버레이 시각화를 익힙니다.

```mermaid
flowchart LR
    A["L1_01 HWC->CHW"] --> B["L1_02 Letterbox"]
    B --> C["L1_03 AlbumentationsX"]
    C --> D["L1_04 COCO<->YOLO"]
    D --> E["L1_05 오버레이 시각화"]
```

## 실습 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 핵심 내용 |
| :--- | :--- | :--- | :--- |
| **L1-01** | [L1_01_hwc_chw_normalize_tensor.py](./L1_01_hwc_chw_normalize_tensor.py) | [L1_01_hwc_chw_normalize_tensor.ipynb](./L1_01_hwc_chw_normalize_tensor.ipynb) | BGR→RGB, HWC→CHW, ImageNet 평균/표준편차 정규화 |
| **L1-02** | [L1_02_yolo_letterbox_padding.py](./L1_02_yolo_letterbox_padding.py) | [L1_02_yolo_letterbox_padding.ipynb](./L1_02_yolo_letterbox_padding.ipynb) | `letterbox_image` 및 `invert_letterbox_boxes` 왕복 검증 |
| **L1-03** | [L1_03_albumentations_basic.py](./L1_03_albumentations_basic.py) | [L1_03_albumentations_basic.ipynb](./L1_03_albumentations_basic.ipynb) | `A.Affine`, `HorizontalFlip`, `RandomBrightnessContrast`, `GaussianBlur` |
| **L1-04** | [L1_04_coco_yolo_bbox_convert.py](./L1_04_coco_yolo_bbox_convert.py) | [L1_04_coco_yolo_bbox_convert.ipynb](./L1_04_coco_yolo_bbox_convert.ipynb) | `coco_to_yolo_bbox` 및 `yolo_to_coco_bbox` 왕복 변환 |
| **L1-05** | [L1_05_bbox_mask_overlay_viz.py](./L1_05_bbox_mask_overlay_viz.py) | [L1_05_bbox_mask_overlay_viz.ipynb](./L1_05_bbox_mask_overlay_viz.ipynb) | 박스·클래스 라벨·반투명 마스크 오버레이 검수 |

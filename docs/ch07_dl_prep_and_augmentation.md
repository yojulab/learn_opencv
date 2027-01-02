# Chapter 07: 딥러닝 데이터 전처리 및 증강

## 학습 목표

1. BGR `uint8` HWC 이미지를 RGB `float32` CHW(NCHW) 정규화 텐서로 변환하고 역변환 오차를 검증할 수 있다.
2. YOLO Letterbox 패딩(`letterbox_image`)과 좌표 역변환(`invert_letterbox_boxes`)으로 왜곡 없는 검출 입력을 구성할 수 있다.
3. AlbumentationsX(2.7.x, `pip install albumentationsx`, `import albumentations as A`) 표준 변환(`A.Affine`, `A.HorizontalFlip`, `A.RandomBrightnessContrast`, `A.GaussianBlur`)으로 이미지와 바운딩 박스를 동기 증강할 수 있다.
4. COCO `[x, y, w, h]`와 YOLO `[cx, cy, w, h]` 좌표계 간 왕복 변환 함수를 구현·검증할 수 있다.
5. 데이터셋 품질 진단(EDA)과 비디오 기반 데이터셋 자동 생성 CLI 심화 과제를 운영할 수 있다.

## 실습 구성

| 단계 | 파일 | 설명 |
| :--- | :--- | :--- |
| L1-01 | `chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_01_hwc_chw_normalize_tensor.py` | HWC→CHW 및 ImageNet 정규화 텐서 변환 |
| L1-02 | `chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_02_yolo_letterbox_padding.py` | YOLO Letterbox 패딩 및 박스 역변환 |
| L1-03 | `chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_03_albumentations_basic.py` | AlbumentationsX 기본 증강 그리드 |
| L1-04 | `chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_04_coco_yolo_bbox_convert.py` | COCO ↔ YOLO 바운딩 박스 좌표 변환 |
| L1-05 | `chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_05_bbox_mask_overlay_viz.py` | 바운딩 박스·클래스 라벨·반투명 마스크 시각화 |
| L2-01 | `chapters/ch07_dl_prep_and_augmentation/L2_practice/L2_01_albumentations_bbox_pipeline.py` | COCO 박스 동기 증강 및 Contact Sheet |
| L2-02 | `chapters/ch07_dl_prep_and_augmentation/L2_practice/L2_02_dataset_eda_validator.py` | 데이터셋 누락·초소형·OOB·불균형 EDA 진단 |
| L3-03 | `chapters/ch07_dl_prep_and_augmentation/L3_advanced/L3_03_video_to_dataset_cli.py` | 비디오 → CLAHE/노이즈 제거 → 증강 데이터셋 CLI |

## 실행 예시

```bash
python3 chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_01_hwc_chw_normalize_tensor.py --view-mode headless
python3 chapters/ch07_dl_prep_and_augmentation/L1_intro/L1_02_yolo_letterbox_padding.py --view-mode headless
python3 chapters/ch07_dl_prep_and_augmentation/L2_practice/L2_01_albumentations_bbox_pipeline.py --view-mode headless
python3 chapters/ch07_dl_prep_and_augmentation/L2_practice/L2_02_dataset_eda_validator.py
python3 chapters/ch07_dl_prep_and_augmentation/L3_advanced/L3_03_video_to_dataset_cli.py --view-mode headless
```

# Chapter 07: 딥러닝 데이터 전처리 및 증강

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **`HWC→CHW` · YOLO Letterbox** | 텐서 규격 일치·비율 왜곡 방지 (객체 검출 학습/추론) | 강제 리사이즈 객체 찌그러짐 → 패딩 유지·좌표 역변환 정합 | 과도한 패딩 비율 시 유효 픽셀 감소 |
| **`AlbumentationsX` BBox 동기 증강** | 소량 결함 데이터 확장·좌표 유지 (데이터셋 구축) | 이미지 단독 변형 시 박스 불일치 → `BboxParams` 동기화 | 과도한 변형은 라벨 노이즈 유발 → 시트 검수 필수 |
| **EDA 검증 · 비디오→데이터셋 CLI** | 라벨 결함 차단·전처리 자동화 (MLOps 파이프라인) | 수작업 검수 누락·반복 병목 → 자동 리포트·CLAHE 증강 CLI | 합성/규칙 증강 도메인 갭 → 실촬영 검수·Label Studio |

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

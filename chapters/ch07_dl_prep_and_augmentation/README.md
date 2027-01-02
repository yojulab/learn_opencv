> 상위 허브: [learn_opencv](../../README.md)

# Chapter 07: 딥러닝 데이터 전처리 및 증강 (DL Prep & Augmentation)

OpenCV 이미지를 딥러닝 모델 입력 텐서(`NCHW`)로 변환하고, YOLO Letterbox 비율 유지 패딩·역변환, COCO/YOLO 바운딩 박스 좌표 변환, AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`) 동기 증강, 데이터셋 품질(EDA) 진단, 비디오 기반 데이터셋 자동 생성 CLI까지 학습합니다.

```mermaid
flowchart LR
    L1["L1_intro: 텐서·Letterbox·변환"] --> L2["L2_practice: 박스 증강·EDA"]
    L2 --> L3["L3_advanced: 심화 과제"]
```

## 단계별 학습 구성

| 단계 | 폴더 | 핵심 주제 | 대표 산출물 |
| :--- | :--- | :--- | :--- |
| **기초 실습** | [L1_intro](./L1_intro/README.md) | HWC→CHW 정규화, Letterbox, AlbumentationsX, COCO↔YOLO 변환, 오버레이 | `L1_01_tensor_stats.json`, `L1_02_letterbox.png`, `L1_05_bbox_mask_overlay.png` |
| **실무 응용** | [L2_practice](./L2_practice/README.md) | 박스 동기 증강 Contact Sheet, 데이터셋 EDA 품질 진단 | `L2_01_bbox_contact_sheet.png`, `L2_02_eda_report.json` |
| **심화 과제** | [L3_advanced](./L3_advanced/README.md) | 비디오 → 프레임 추출 → CLAHE → 증강 데이터셋 CLI | `L3_03_dataset_summary.json`, `L3_03_dataset_summary.png` |

## 참고 문서

- 챕터 이론 및 실행 가이드: [docs/ch07_dl_prep_and_augmentation.md](../../docs/ch07_dl_prep_and_augmentation.md)

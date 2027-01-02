> 상위 허브: [learn_opencv](../../README.md)

# Chapter 07: 딥러닝 데이터 전처리 및 증강 (DL Prep & Augmentation)

OpenCV 이미지를 딥러닝 모델 입력 텐서(`NCHW`)로 변환하고, YOLO Letterbox 비율 유지 패딩·역변환, COCO/YOLO 바운딩 박스 좌표 변환, AlbumentationsX(`pip install albumentationsx`, `import albumentations as A`) 동기 증강, 데이터셋 품질(EDA) 진단, 비디오 기반 데이터셋 자동 생성 CLI까지 학습합니다.

### 왜 배우는가 · 현업 적용 예시 · 이전 한계와 해결

| 기법/기능 | 사용 이유 & 업무 예시 | 이전 방식의 한계 → 해결점 | 부족한 점(주의/보완) |
| :--- | :--- | :--- | :--- |
| **`HWC→CHW` 정규화 · Letterbox** | PyTorch/YOLO 입력 규격 일치 및 종횡비 보존 (객체 검출 추론/학습) | 강제 정사각형 리사이즈는 객체 찌그러짐·박스 오차 유발 → 패딩·좌표 역변환 정합 보장 | 패딩 영역 비율이 과도하면 유효 픽셀 정보 감소 → 입력 해상도/비율 최적화 필요 |
| **COCO↔YOLO 변환 · `AlbumentationsX` 동기 증강** | 소량 제조 데이터 확장 및 좌표 무결성 유지 (결함 검출 학습셋 구축) | 이미지에만 회전/자르기 적용 시 박스 좌표 불일치 → `BboxParams(min_visibility=0.3)` 동기화 | 과도한 증강은 비현실적 결함 생성·라벨 노이즈 유발 → Contact Sheet 육안 검수 필수 |
| **데이터셋 EDA · 비디오→데이터셋 CLI** | 누락·초소형·이탈 박스 사전 차단 및 학습셋 자동 생성 (MLOps 파이프라인) | 수작업 검수는 대량 라벨 결함 놓침 → 자동 EDA 리포트 & 프레임 추출·CLAHE·증강 CLI | 합성/규칙 증강만으로는 현장 도메인 갭 잔존 → 실촬영 검수·Label Studio 연동 |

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

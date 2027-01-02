# Chapter 05. 에지 검출·모폴로지·윤곽선 및 결함 탐지

> 상위 허브: [learn_opencv README](../../README.md) | 챕터 해설: [docs/ch05_edge_morph_contour.md](../../docs/ch05_edge_morph_contour.md)

1차/2차 미분 기반 에지 검출(Sobel, Laplacian, Canny)과 모폴로지 연산(Erosion, Dilation, Opening, Closing)으로 마스크를 정제하고, 윤곽선 계층·회전 박스 분석과 차영상(`absdiff`) 결함 탐지 파이프라인을 구현합니다.

## 학습 흐름 (5단계 가이드)

```mermaid
flowchart LR
    S1["1단계: Sobel/Laplacian 미분"] --> S2["2단계: Canny 임계값 스윕"]
    S2 --> S3["3단계: 모폴로지 연산"]
    S3 --> S4["4단계: 윤곽선 계층·필터"]
    S4 --> S5["5단계: ROI 크롭·차영상 결함"]
```

| 단계 | 핵심 개념 | 실습 파일 |
| :---: | :--- | :--- |
| 1단계 | Sobel X/Y 기울기 크기 및 Laplacian 2차 미분 | [L1_01_sobel_laplacian_grad.py](./L1_intro/L1_01_sobel_laplacian_grad.py) |
| 2단계 | Canny 히스테리시스 임계값 쌍 스윕 비교 | [L1_02_canny_edge_detector.py](./L1_intro/L1_02_canny_edge_detector.py) |
| 3단계 | 침식·팽창·열기(Opening)·닫기(Closing) | [L1_03_morphology_erode_dilate.py](./L1_intro/L1_03_morphology_erode_dilate.py) |
| 4단계 | `findContours`, 면적 필터링, 계층(hierarchy) 통계 | [L1_04_contours_hierarchy.py](./L1_intro/L1_04_contours_hierarchy.py) |
| 5단계 | `boundingRect` vs `minAreaRect` 및 실무 파이프라인 | [L1_05_bounding_minarearect.py](./L1_intro/L1_05_bounding_minarearect.py), [L2_practice](./L2_practice/README.md) |

## 디렉터리 구성

| 경로 | 구분 | 설명 |
| :--- | :---: | :--- |
| [L1_intro/README.md](./L1_intro/README.md) | 기초 개념 | Jupytext `# %%` 셀 기반 에지·모폴로지·윤곽선 실습 (`.py` / `.ipynb`) |
| [L2_practice/README.md](./L2_practice/README.md) | 실무 적용 | 부품 자동 ROI 추출기 및 기준 영상 차영상 결함 탐지기 |

## 실행 방법

```bash
python3 chapters/ch05_edge_morph_contour/L1_intro/L1_02_canny_edge_detector.py --view-mode headless
python3 chapters/ch05_edge_morph_contour/L2_practice/L2_01_part_contour_roi_pipeline.py --view-mode headless
python3 chapters/ch05_edge_morph_contour/L2_practice/L2_02_reference_diff_defect.py --view-mode headless
```

## 심화 과제

1. `L2_01_part_contour_roi_pipeline.py`에서 추출된 ROI 크롭 이미지에 `aspect_ratio` 및 `solidity` 필터를 추가해 비정상 형상을 자동 분류하세요.
2. `L2_02_reference_diff_defect.py`에서 `diff_thresh`(15, 30, 50)와 `min_defect_area`(50, 150, 300)를 변경하며 검출 결함 수와 총 결함 면적의 민감도 표를 작성하세요.

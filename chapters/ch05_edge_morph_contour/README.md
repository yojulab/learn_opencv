# Chapter 05. 에지 검출·모폴로지·윤곽선 및 결함 탐지

> 상위 허브: [learn_opencv README](../../README.md) | 챕터 해설: [docs/ch05_edge_morph_contour.md](../../docs/ch05_edge_morph_contour.md)

1차/2차 미분 기반 에지 검출(Sobel, Laplacian, Canny)과 모폴로지 연산(Erosion, Dilation, Opening, Closing)으로 마스크를 정제하고, 윤곽선 계층·회전 박스 분석과 차영상(`absdiff`) 결함 탐지 파이프라인을 구현합니다.

### 왜 배우는가 · 현업 적용 예시 · 이전 한계와 해결

| 기법/기능 | 사용 이유 & 업무 예시 | 이전 방식의 한계 → 해결점 | 부족한 점(주의/보완) |
| :--- | :--- | :--- | :--- |
| **`Canny` 히스테리시스 에지** | 얇고 끊김이 적은 부품 외곽선 추출 (치수 측정·패턴 정렬) | Sobel/Laplacian은 두꺼운 에지와 잡음 다수 → 이중 임계값·비최대 억제로 정교화 | 임계값 쌍이 조도·질감에 민감 → 사전 블러 및 파라미터 스윕 필요 |
| **모폴로지 (Opening/Closing)** | 이진 마스크의 작은 잡티 제거·미세 구멍 메우기 (결함 마스크 후처리) | 단순 이진화 결과는 점 노이즈와 끊긴 윤곽 다수 → 침식/팽창 조합으로 형상 보존 정제 | 커널이 크면 실제 미세 스크래치까지 소실 → 대상 결함 크기 기반 커널 선정 |
| **컨투어 · `minAreaRect` · `absdiff`** | 부품 계수·기울기 정렬·정상 대비 결함 탐지 (외관 스크래치·찍힘 검사) | 픽셀 마스크만으로는 객체 개수·면적·회전각 산출 불가 → 계층 윤곽선·차영상 박스화 | 위치 정렬 오차나 조명 변화에 오탐 발생, 정지 영상 한계 → **Ch.06 비디오** 연계 |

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

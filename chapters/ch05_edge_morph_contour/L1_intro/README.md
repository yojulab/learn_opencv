# Chapter 05 — L1 기초 실습 (`L1_intro`)

> 상위 허브: [Chapter 05 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

모든 스크립트는 최상위 `# %%` Jupytext 셀 구조로 구성되어 있으며 Head/Headless 환경 모두에서 안전하게 동작합니다.

> **왜 `L1_intro` 단계가 필요한가**: 차영상 결함 검출을 곧장 실행하면 임계값 과다·커널 팽창·계층 오해로 정상 부품을 결함으로 오탐합니다. 에지·모폴로지·윤곽선 원리를 먼저 확인하고 **`L2_practice`**에서 자동 ROI·결함 검출기로 통합합니다.

## 실습 파이프라인

```mermaid
flowchart LR
    L1["L1_01 Sobel/Laplacian"] --> L2["L1_02 Canny Sweep"]
    L2 --> L3["L1_03 Morphology"]
    L3 --> L4["L1_04 Contours/Hierarchy"]
    L4 --> L5["L1_05 bounding/minAreaRect"]
```

## 파일 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 사용 이유 & 핵심 API (한계·보완) | 주요 산출물 (`outputs/ch05/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L1_01_sobel_laplacian_grad.py](./L1_01_sobel_laplacian_grad.py) | [L1_01_sobel_laplacian_grad.ipynb](./L1_01_sobel_laplacian_grad.ipynb) | 방향성 경계 강도 추출용 `Sobel`/`Laplacian` (잡음 민감·두꺼운 에지) | `l1_01_grad_grid.png` |
| 02 | [L1_02_canny_edge_detector.py](./L1_02_canny_edge_detector.py) | [L1_02_canny_edge_detector.ipynb](./L1_02_canny_edge_detector.ipynb) | 얇고 연속된 윤곽선 검출용 `Canny` 이중 임계값 (조도별 재조정 필요) | `l1_02_canny_sweep_grid.png` |
| 03 | [L1_03_morphology_erode_dilate.py](./L1_03_morphology_erode_dilate.py) | [L1_03_morphology_erode_dilate.ipynb](./L1_03_morphology_erode_dilate.ipynb) | 미세 잡티 제거·구멍 메우기용 `Opening`/`Closing` (과대 커널 시 미세 결함 소실) | `l1_03_morphology_grid.png` |
| 04 | [L1_04_contours_hierarchy.py](./L1_04_contours_hierarchy.py) | [L1_04_contours_hierarchy.ipynb](./L1_04_contours_hierarchy.ipynb) | 이진 마스크의 객체 계수·내외곽 구분용 `findContours` (겹침 객체 분리 한계) | `l1_04_contours_grid.png` |
| 05 | [L1_05_bounding_minarearect.py](./L1_05_bounding_minarearect.py) | [L1_05_bounding_minarearect.ipynb](./L1_05_bounding_minarearect.ipynb) | 회전 부품의 정확한 크기·각도 측정용 `minAreaRect` (축정렬 박스 대비 여백 감소) | `l1_05_rect_compare_grid.png` |

## 공통 CLI 옵션

- `--view-mode {auto,head,headless}`: 기본값 `None`(환경 변수 `VIEW_MODE` 또는 자동 감지 사용)

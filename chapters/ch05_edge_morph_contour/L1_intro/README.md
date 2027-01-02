# Chapter 05 — L1 기초 실습 (`L1_intro`)

> 상위 허브: [Chapter 05 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

모든 스크립트는 최상위 `# %%` Jupytext 셀 구조로 구성되어 있으며 Head/Headless 환경 모두에서 안전하게 동작합니다.

## 실습 파이프라인

```mermaid
flowchart LR
    L1["L1_01 Sobel/Laplacian"] --> L2["L1_02 Canny Sweep"]
    L2 --> L3["L1_03 Morphology"]
    L3 --> L4["L1_04 Contours/Hierarchy"]
    L4 --> L5["L1_05 bounding/minAreaRect"]
```

## 파일 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 핵심 API | 주요 산출물 (`outputs/ch05/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L1_01_sobel_laplacian_grad.py](./L1_01_sobel_laplacian_grad.py) | [L1_01_sobel_laplacian_grad.ipynb](./L1_01_sobel_laplacian_grad.ipynb) | `cv2.Sobel`, `cv2.Laplacian` | `l1_01_grad_grid.png` |
| 02 | [L1_02_canny_edge_detector.py](./L1_02_canny_edge_detector.py) | [L1_02_canny_edge_detector.ipynb](./L1_02_canny_edge_detector.ipynb) | `cv2.Canny` | `l1_02_canny_sweep_grid.png` |
| 03 | [L1_03_morphology_erode_dilate.py](./L1_03_morphology_erode_dilate.py) | [L1_03_morphology_erode_dilate.ipynb](./L1_03_morphology_erode_dilate.ipynb) | `cv2.erode`, `cv2.dilate`, `cv2.morphologyEx` | `l1_03_morphology_grid.png` |
| 04 | [L1_04_contours_hierarchy.py](./L1_04_contours_hierarchy.py) | [L1_04_contours_hierarchy.ipynb](./L1_04_contours_hierarchy.ipynb) | `cv2.findContours`, `cv2.contourArea` | `l1_04_contours_grid.png` |
| 05 | [L1_05_bounding_minarearect.py](./L1_05_bounding_minarearect.py) | [L1_05_bounding_minarearect.ipynb](./L1_05_bounding_minarearect.ipynb) | `cv2.boundingRect`, `cv2.minAreaRect` | `l1_05_rect_compare_grid.png` |

## 공통 CLI 옵션

- `--view-mode {auto,head,headless}`: 기본값 `None`(환경 변수 `VIEW_MODE` 또는 자동 감지 사용)

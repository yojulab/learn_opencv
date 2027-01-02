# ch02 / L1_intro — 기하 변환 & ROI 원리

> 상위 허브: [ch02_geometry_and_roi](../README.md) · 저장소 루트: [learn_opencv](../../../README.md)

각 `.py` 스크립트는 Jupytext `# %%` 셀 구조로 CLI 실행과 Jupyter 노트북(`.ipynb`) 실행을 모두 지원합니다.

```mermaid
flowchart LR
    S1["L1_01 보간법"] --> S2["L1_02 크롭/회전"]
    S2 --> S3["L1_03 아핀"]
    S3 --> S4["L1_04 투시"]
    S4 --> S5["L1_05 ROI 선택"]
```

## 실습 파일 목록

| 번호 | Python 스크립트 | Jupyter 노트북 | 핵심 개념 |
| :---: | :--- | :--- | :--- |
| 01 | [L1_01_resize_interpolations.py](./L1_01_resize_interpolations.py) | [L1_01_resize_interpolations.ipynb](./L1_01_resize_interpolations.ipynb) | `INTER_AREA`, `INTER_LINEAR`, `INTER_CUBIC` 비교 |
| 02 | [L1_02_crop_flip_rotate.py](./L1_02_crop_flip_rotate.py) | [L1_02_crop_flip_rotate.ipynb](./L1_02_crop_flip_rotate.ipynb) | 슬라이싱 크롭, 반전, 회전 행렬 |
| 03 | [L1_03_affine_transform.py](./L1_03_affine_transform.py) | [L1_03_affine_transform.ipynb](./L1_03_affine_transform.ipynb) | 3점 아핀 변환(`getAffineTransform`) |
| 04 | [L1_04_perspective_homography.py](./L1_04_perspective_homography.py) | [L1_04_perspective_homography.ipynb](./L1_04_perspective_homography.ipynb) | 4점 투시 변환(`getPerspectiveTransform`) |
| 05 | [L1_05_roi_mouse_vs_config.py](./L1_05_roi_mouse_vs_config.py) | [L1_05_roi_mouse_vs_config.ipynb](./L1_05_roi_mouse_vs_config.ipynb) | Head `selectROI` vs Headless JSON 템플릿 |

## 실행 예시

```bash
python chapters/ch02_geometry_and_roi/L1_intro/L1_01_resize_interpolations.py --view-mode headless
python chapters/ch02_geometry_and_roi/L1_intro/L1_04_perspective_homography.py --view-mode headless
```

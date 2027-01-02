# Chapter 03 — L1 기초 실습 (`L1_intro`)

> 상위 허브: [Chapter 03 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

모든 스크립트는 최상위 `# %%` Jupytext 셀 구조로 작성되어 터미널 실행과 Jupyter 노트북 변환(`.ipynb`) 실행을 모두 지원합니다.

## 실습 파이프라인

```mermaid
flowchart LR
    L1["L1_01 밝기·명암비"] --> L2["L1_02 히스토그램"]
    L2 --> L3["L1_03 HE vs CLAHE"]
    L3 --> L4["L1_04 HSV/LAB 분해"]
    L4 --> L5["L1_05 HSV inRange"]
```

## 파일 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 핵심 API | 주요 산출물 (`outputs/ch03/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L1_01_brightness_contrast_clip.py](./L1_01_brightness_contrast_clip.py) | [L1_01_brightness_contrast_clip.ipynb](./L1_01_brightness_contrast_clip.ipynb) | `cv2.convertScaleAbs`, `np.clip` | `l1_01_brightness_contrast_grid.png` |
| 02 | [L1_02_histogram_calc_plot.py](./L1_02_histogram_calc_plot.py) | [L1_02_histogram_calc_plot.ipynb](./L1_02_histogram_calc_plot.ipynb) | `cv2.calcHist`, Matplotlib `Agg` | `l1_02_histogram_plot.png` |
| 03 | [L1_03_he_and_clahe.py](./L1_03_he_and_clahe.py) | [L1_03_he_and_clahe.ipynb](./L1_03_he_and_clahe.ipynb) | `cv2.equalizeHist`, `cv2.createCLAHE` | `l1_03_he_vs_clahe_grid.png` |
| 04 | [L1_04_hsv_lab_conversion.py](./L1_04_hsv_lab_conversion.py) | [L1_04_hsv_lab_conversion.ipynb](./L1_04_hsv_lab_conversion.ipynb) | `cv2.cvtColor`, `cv2.split` | `l1_04_hsv_lab_grid.png` |
| 05 | [L1_05_hsv_inrange_masking.py](./L1_05_hsv_inrange_masking.py) | [L1_05_hsv_inrange_masking.ipynb](./L1_05_hsv_inrange_masking.ipynb) | `cv2.inRange`, `cv2.bitwise_and` | `l1_05_hsv_inrange_grid.png` |

## 공통 CLI 옵션

- `--view-mode {auto,head,headless}`: 기본값 `None`(환경 변수 `VIEW_MODE` 또는 자동 감지 사용)

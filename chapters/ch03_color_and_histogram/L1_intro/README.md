# Chapter 03 — L1 기초 실습 (`L1_intro`)

> 상위 허브: [Chapter 03 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

모든 스크립트는 최상위 `# %%` Jupytext 셀 구조로 작성되어 터미널 실행과 Jupyter 노트북 변환(`.ipynb`) 실행을 모두 지원합니다.

> **왜 `L1_intro` 단계가 필요한가**: 대비 보정과 색상 마스킹을 바로 묶으면 `uint8` 오버플로우나 전역 HE 포화 같은 원인을 놓칩니다. 히스토그램·색공간별 효과를 먼저 분리 확인한 뒤 **`L2_practice`**에서 역광 보정·다색 검사기로 통합합니다.

## 실습 파이프라인

```mermaid
flowchart LR
    L1["L1_01 밝기·명암비"] --> L2["L1_02 히스토그램"]
    L2 --> L3["L1_03 HE vs CLAHE"]
    L3 --> L4["L1_04 HSV/LAB 분해"]
    L4 --> L5["L1_05 HSV inRange"]
```

## 파일 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 사용 이유 & 핵심 API (한계·보완) | 주요 산출물 (`outputs/ch03/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L1_01_brightness_contrast_clip.py](./L1_01_brightness_contrast_clip.py) | [L1_01_brightness_contrast_clip.ipynb](./L1_01_brightness_contrast_clip.ipynb) | 오버플로우 반전 방지용 `convertScaleAbs`·`np.clip` (역광·암부 동시 개선 불가) | `l1_01_brightness_contrast_grid.png` |
| 02 | [L1_02_histogram_calc_plot.py](./L1_02_histogram_calc_plot.py) | [L1_02_histogram_calc_plot.ipynb](./L1_02_histogram_calc_plot.ipynb) | 포화·암부 쏠림 정량 진단용 `calcHist` (공간 위치 정보는 상실) | `l1_02_histogram_plot.png` |
| 03 | [L1_03_he_and_clahe.py](./L1_03_he_and_clahe.py) | [L1_03_he_and_clahe.ipynb](./L1_03_he_and_clahe.ipynb) | 전역 HE 포화 한계를 타일별 대비 제한 `CLAHE`로 해결 (노이즈 증폭 주의) | `l1_03_he_vs_clahe_grid.png` |
| 04 | [L1_04_hsv_lab_conversion.py](./L1_04_hsv_lab_conversion.py) | [L1_04_hsv_lab_conversion.ipynb](./L1_04_hsv_lab_conversion.ipynb) | 조도·색상 분리 보정용 `HSV`/`LAB` 변환 (OpenCV `H` 범위 0~179 주의) | `l1_04_hsv_lab_grid.png` |
| 05 | [L1_05_hsv_inrange_masking.py](./L1_05_hsv_inrange_masking.py) | [L1_05_hsv_inrange_masking.ipynb](./L1_05_hsv_inrange_masking.ipynb) | 조명 변화에 강건한 색상 추출용 `inRange`·`bitwise_and` (Red 2구간 분리 필요) | `l1_05_hsv_inrange_grid.png` |

## 공통 CLI 옵션

- `--view-mode {auto,head,headless}`: 기본값 `None`(환경 변수 `VIEW_MODE` 또는 자동 감지 사용)

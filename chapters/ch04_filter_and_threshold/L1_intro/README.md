# Chapter 04 — L1 기초 실습 (`L1_intro`)

> 상위 허브: [Chapter 04 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

모든 스크립트는 최상위 `# %%` Jupytext 셀 구조를 사용하며 Head/Headless 환경 모두에서 비블로킹으로 실행됩니다.

## 실습 파이프라인

```mermaid
flowchart LR
    L1["L1_01 합성 노이즈"] --> L2["L1_02 Blur/Gaussian/Median"]
    L2 --> L3["L1_03 Bilateral"]
    L3 --> L4["L1_04 Fixed vs Otsu"]
    L4 --> L5["L1_05 Adaptive"]
```

## 파일 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 핵심 API | 주요 산출물 (`outputs/ch04/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L1_01_synthetic_noise_gen.py](./L1_01_synthetic_noise_gen.py) | [L1_01_synthetic_noise_gen.ipynb](./L1_01_synthetic_noise_gen.ipynb) | `np.random.default_rng` | `l1_01_noise_grid.png` |
| 02 | [L1_02_blur_gaussian_median.py](./L1_02_blur_gaussian_median.py) | [L1_02_blur_gaussian_median.ipynb](./L1_02_blur_gaussian_median.ipynb) | `cv2.blur`, `cv2.GaussianBlur`, `cv2.medianBlur` | `l1_02_blur_compare_grid.png` |
| 03 | [L1_03_bilateral_edge_preserve.py](./L1_03_bilateral_edge_preserve.py) | [L1_03_bilateral_edge_preserve.ipynb](./L1_03_bilateral_edge_preserve.ipynb) | `cv2.bilateralFilter` | `l1_03_bilateral_sweep_grid.png` |
| 04 | [L1_04_global_otsu_threshold.py](./L1_04_global_otsu_threshold.py) | [L1_04_global_otsu_threshold.ipynb](./L1_04_global_otsu_threshold.ipynb) | `cv2.threshold`, `cv2.THRESH_OTSU` | `l1_04_otsu_grid.png` |
| 05 | [L1_05_adaptive_threshold.py](./L1_05_adaptive_threshold.py) | [L1_05_adaptive_threshold.ipynb](./L1_05_adaptive_threshold.ipynb) | `cv2.adaptiveThreshold` | `l1_05_adaptive_grid.png` |

## 공통 CLI 옵션

- `--view-mode {auto,head,headless}`: 기본값 `None`(환경 변수 `VIEW_MODE` 또는 자동 감지 사용)

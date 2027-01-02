# Chapter 04 — L1 기초 실습 (`L1_intro`)

> 상위 허브: [Chapter 04 README](../README.md) | 저장소 루트: [learn_opencv README](../../../README.md)

모든 스크립트는 최상위 `# %%` Jupytext 셀 구조를 사용하며 Head/Headless 환경 모두에서 비블로킹으로 실행됩니다.

> **왜 `L1_intro` 단계가 필요한가**: 노이즈 특성과 필터·이진화 원리를 분리해 확인하지 않으면 “무조건 GaussianBlur + 고정 임계값” 습관으로 결함을 뭉개거나 그림자를 놓칩니다. 정량 속도·PSNR 벤치는 **`L2_practice`**에서 수행합니다.

## 실습 파이프라인

```mermaid
flowchart LR
    L1["L1_01 합성 노이즈"] --> L2["L1_02 Blur/Gaussian/Median"]
    L2 --> L3["L1_03 Bilateral"]
    L3 --> L4["L1_04 Fixed vs Otsu"]
    L4 --> L5["L1_05 Adaptive"]
```

## 파일 목록

| 번호 | 스크립트 (`.py`) | 노트북 (`.ipynb`) | 사용 이유 & 핵심 API (한계·보완) | 주요 산출물 (`outputs/ch04/`) |
| :---: | :--- | :--- | :--- | :--- |
| 01 | [L1_01_synthetic_noise_gen.py](./L1_01_synthetic_noise_gen.py) | [L1_01_synthetic_noise_gen.ipynb](./L1_01_synthetic_noise_gen.ipynb) | 재현 가능한 필터 평가용 Gaussian·소금후추 혼합 노이즈 생성 (실센서 패턴 단순화) | `l1_01_noise_grid.png` |
| 02 | [L1_02_blur_gaussian_median.py](./L1_02_blur_gaussian_median.py) | [L1_02_blur_gaussian_median.ipynb](./L1_02_blur_gaussian_median.ipynb) | 임펄스 노이즈에서 `Median` 우위 대조 (선형 블러는 경계 흐림·잡음 잔존) | `l1_02_blur_compare_grid.png` |
| 03 | [L1_03_bilateral_edge_preserve.py](./L1_03_bilateral_edge_preserve.py) | [L1_03_bilateral_edge_preserve.ipynb](./L1_03_bilateral_edge_preserve.ipynb) | 경계 선명도 보존 평활화용 `bilateralFilter` (연산 비용이 커 속도 확인 필수) | `l1_03_bilateral_sweep_grid.png` |
| 04 | [L1_04_global_otsu_threshold.py](./L1_04_global_otsu_threshold.py) | [L1_04_global_otsu_threshold.ipynb](./L1_04_global_otsu_threshold.ipynb) | 수동 임계값 한계 보완용 `THRESH_OTSU` (그림자·불균일 조명에선 실패) | `l1_04_otsu_grid.png` |
| 05 | [L1_05_adaptive_threshold.py](./L1_05_adaptive_threshold.py) | [L1_05_adaptive_threshold.ipynb](./L1_05_adaptive_threshold.ipynb) | 그림자·불균일 조명 대응 `adaptiveThreshold` (균일 배경 미세 반점 주의) | `l1_05_adaptive_grid.png` |

## 공통 CLI 옵션

- `--view-mode {auto,head,headless}`: 기본값 `None`(환경 변수 `VIEW_MODE` 또는 자동 감지 사용)

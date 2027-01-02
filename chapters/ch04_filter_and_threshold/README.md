# Chapter 04. 공간 필터링과 이진화(Thresholding)

> 상위 허브: [learn_opencv README](../../README.md) | 챕터 해설: [docs/ch04_filter_and_threshold.md](../../docs/ch04_filter_and_threshold.md)

합성 노이즈 생성부터 선형·비선형 공간 필터(Box, Gaussian, Median, Bilateral)의 특성과 속도·품질(PSNR) 트레이드오프를 분석하고, 전역·Otsu·적응형 이진화로 불균일 조명 영상을 안정적으로 분리합니다.

## 학습 흐름 (5단계 가이드)

```mermaid
flowchart LR
    S1["1단계: 합성 노이즈 생성"] --> S2["2단계: Box/Gaussian/Median"]
    S2 --> S3["3단계: Bilateral 에지 보존"]
    S3 --> S4["4단계: 고정 vs Otsu 이진화"]
    S4 --> S5["5단계: 적응형 이진화·벤치마크"]
```

| 단계 | 핵심 개념 | 실습 파일 |
| :---: | :--- | :--- |
| 1단계 | Gaussian + Salt & Pepper 혼합 노이즈 모델링 | [L1_01_synthetic_noise_gen.py](./L1_intro/L1_01_synthetic_noise_gen.py) |
| 2단계 | 노이즈 유형별 Box / Gaussian / Median 필터 비교 | [L1_02_blur_gaussian_median.py](./L1_intro/L1_02_blur_gaussian_median.py) |
| 3단계 | `cv2.bilateralFilter`의 `sigmaColor` / `sigmaSpace` 스윕 | [L1_03_bilateral_edge_preserve.py](./L1_intro/L1_03_bilateral_edge_preserve.py) |
| 4단계 | 고정 임계값 vs `THRESH_OTSU` 자동 임계값 | [L1_04_global_otsu_threshold.py](./L1_intro/L1_04_global_otsu_threshold.py) |
| 5단계 | `ADAPTIVE_THRESH_GAUSSIAN_C` vs Mean 및 실무 벤치마크 | [L1_05_adaptive_threshold.py](./L1_intro/L1_05_adaptive_threshold.py), [L2_practice](./L2_practice/README.md) |

## 디렉터리 구성

| 경로 | 구분 | 설명 |
| :--- | :---: | :--- |
| [L1_intro/README.md](./L1_intro/README.md) | 기초 개념 | Jupytext `# %%` 셀 기반 필터·이진화 핵심 API (`.py` / `.ipynb`) |
| [L2_practice/README.md](./L2_practice/README.md) | 실무 적용 | 필터 PSNR/지연시간 벤치마크 및 불균일 조명 이진화 파이프라인 |

## 실행 방법

```bash
python3 chapters/ch04_filter_and_threshold/L1_intro/L1_01_synthetic_noise_gen.py --view-mode headless
python3 chapters/ch04_filter_and_threshold/L2_practice/L2_01_filter_speed_quality_bench.py --repeats 5
python3 chapters/ch04_filter_and_threshold/L2_practice/L2_02_uneven_light_binarizer.py --view-mode headless
```

## 심화 과제

1. `L2_01_filter_speed_quality_bench.py`에서 `noisy_part.png` 외에 고밀도 Salt & Pepper(`prob=0.05`) 영상을 입력으로 추가하고, Median과 Bilateral의 PSNR 역전 구간을 정리하세요.
2. `L2_02_uneven_light_binarizer.py`의 `block_size`(15, 25, 41)와 `C`(2, 5, 10)를 조합해 배경 격자 노이즈가 최소화된 최적 파라미터를 선정하세요.

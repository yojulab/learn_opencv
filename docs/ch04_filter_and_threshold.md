# Chapter 04 해설: 공간 필터링과 이진화(Thresholding)

> 상위 허브: [learn_opencv README](../README.md) | 실습 폴더: [chapters/ch04_filter_and_threshold](../chapters/ch04_filter_and_threshold/README.md)

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **`Median` / `Bilateral` 필터** | 소금후추 노이즈 제거·경계 보존 (PCB·센서 열화 영상 복원) | 선형 블러의 임펄스 잔존·에지 흐림 → 비선형 필터·PSNR 벤치 | `Bilateral` 연산 비용 큼, 과대 커널 시 미세 결함 손실 |
| **`Otsu` 자동 임계값** | 이중봉 조명 환경 무인 이진화 (고정 조명 부품 분리) | 수동 임계값 반복 튜닝 → 분산 최대화 자동 산출 | 그림자·단일봉 분포에서 붕괴 → `Adaptive`로 전환 |
| **`Adaptive Threshold`** | 불균일 조명·그림자 하 문자/부품 분리 (OCR·라벨 판독) | 전역 임계값 하나로 암부 소실 → 국소 블록 기준 분리 | 균일 배경 미세 반점 발생 → **Ch.05 모폴로지 정제** |

## 1. 학습 목표

- 가우시안 노이즈와 소금-후추(임펄스) 노이즈의 통계적 특성을 이해하고 재현 가능한 합성 데이터를 생성한다.
- Box, Gaussian, Median, Bilateral 필터의 에지 보존력과 연산 비용(ms)·복원 품질(PSNR)을 비교한다.
- 전역 고정 임계값, Otsu 자동 임계값, 국소 적응 임계값(Mean/Gaussian)의 적용 조건을 구분한다.

## 2. 핵심 개념 정리

```mermaid
flowchart LR
    IN["노이즈/역광 영상"] --> FILT["노이즈 유형 맞춤 필터링"]
    FILT --> BIN["전역/Otsu vs 적응형 이진화"]
    BIN --> POST["소형 점 노이즈 제거"]
    POST --> OUT["후속 윤곽선·ROI 단계 전달"]
```

| 필터 / 이진화 | 강점 | 한계 | 권장 상황 |
| :--- | :--- | :--- | :--- |
| `GaussianBlur` | 가우시안 잡음 억제, 매우 빠름 | 윤곽선이 뭉개짐 | 에지/이진화 전 기본 평활화 |
| `medianBlur` | 소금-후추 임펄스 잡음에 최강 | 큰 커널에서 질감 손실 | 센서 데드픽셀·점 노이즈 |
| `bilateralFilter` | 에지 경계 보존 평활화 | 연산량(ms)이 상대적으로 큼 | 표면 결함·문자 경계 보존 |
| `THRESH_OTSU` | 이봉 분포에서 임계값 자동 산출 | 불균일 조명에서 붕괴 | 조명이 균일한 단색 배경 |
| `adaptiveThreshold` | 그림자·역광 환경에 강건 | 배경 평탄 영역 미세 잡음 | 저조도·역광·문서/부품 스캔 |

## 3. 실습 매핑

- [L1_01_synthetic_noise_gen.py](../chapters/ch04_filter_and_threshold/L1_intro/L1_01_synthetic_noise_gen.py)
- [L1_02_blur_gaussian_median.py](../chapters/ch04_filter_and_threshold/L1_intro/L1_02_blur_gaussian_median.py)
- [L1_03_bilateral_edge_preserve.py](../chapters/ch04_filter_and_threshold/L1_intro/L1_03_bilateral_edge_preserve.py)
- [L1_04_global_otsu_threshold.py](../chapters/ch04_filter_and_threshold/L1_intro/L1_04_global_otsu_threshold.py)
- [L1_05_adaptive_threshold.py](../chapters/ch04_filter_and_threshold/L1_intro/L1_05_adaptive_threshold.py)
- [L2_01_filter_speed_quality_bench.py](../chapters/ch04_filter_and_threshold/L2_practice/L2_01_filter_speed_quality_bench.py)
- [L2_02_uneven_light_binarizer.py](../chapters/ch04_filter_and_threshold/L2_practice/L2_02_uneven_light_binarizer.py)

## 4. 트러블슈팅 체크리스트

- `medianBlur` 또는 `GaussianBlur`에서 예외가 발생하면 커널 크기(`ksize`)가 양의 홀수인지 확인합니다.
- `adaptiveThreshold`의 `blockSize`는 반드시 3 이상의 홀수여야 합니다.
- 역광 이진화 후 배경 격자가 튀는 경우 `blockSize`를 키우고 `C` 값을 올리거나 `MORPH_OPEN`을 후처리로 적용합니다.

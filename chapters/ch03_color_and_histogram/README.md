# Chapter 03. 컬러 공간 변환과 히스토그램 보정

> 상위 허브: [learn_opencv README](../../README.md) | 챕터 해설: [docs/ch03_color_and_histogram.md](../../docs/ch03_color_and_histogram.md)

저조도·역광 환경에서 픽셀 밝기/명암비를 안전하게 보정하고, 채널별 히스토그램 분석, 전역 HE vs 국소 CLAHE, HSV/LAB 컬러 공간 분해 및 `cv2.inRange` 색상 마스킹 파이프라인을 익힙니다.

## 학습 흐름 (5단계 가이드)

```mermaid
flowchart LR
    S1["1단계: 밝기·명암비 클리핑"] --> S2["2단계: 히스토그램 계산·시각화"]
    S2 --> S3["3단계: HE vs CLAHE 대조"]
    S3 --> S4["4단계: HSV·LAB 공간 분해"]
    S4 --> S5["5단계: 마스킹 및 실무 검사기"]
```

| 단계 | 핵심 개념 | 실습 파일 |
| :---: | :--- | :--- |
| 1단계 | `convertScaleAbs` vs `np.clip` 오버플로우 방지 | [L1_01_brightness_contrast_clip.py](./L1_intro/L1_01_brightness_contrast_clip.py) |
| 2단계 | `cv2.calcHist` 채널별 분포 및 Matplotlib `Agg` 저장 | [L1_02_histogram_calc_plot.py](./L1_intro/L1_02_histogram_calc_plot.py) |
| 3단계 | 전역 평활화(HE)와 국소 적응 평활화(CLAHE) 비교 | [L1_03_he_and_clahe.py](./L1_intro/L1_03_he_and_clahe.py) |
| 4단계 | BGR → HSV / LAB 변환 및 채널별 시각화 그리드 | [L1_04_hsv_lab_conversion.py](./L1_intro/L1_04_hsv_lab_conversion.py) |
| 5단계 | `cv2.inRange` 다중 색상 마스킹 및 실무 파이프라인 | [L1_05_hsv_inrange_masking.py](./L1_intro/L1_05_hsv_inrange_masking.py), [L2_practice](./L2_practice/README.md) |

## 디렉터리 구성

| 경로 | 구분 | 설명 |
| :--- | :---: | :--- |
| [L1_intro/README.md](./L1_intro/README.md) | 기초 개념 | Jupytext `# %%` 셀 기반 핵심 API 실습 (`.py` / `.ipynb`) |
| [L2_practice/README.md](./L2_practice/README.md) | 실무 적용 | 저조도 LAB-CLAHE 보정기 및 강건 HSV 컬러 검사기 |

## 실행 방법

```bash
# 기초 실습 (Headless 자동 저장)
python3 chapters/ch03_color_and_histogram/L1_intro/L1_01_brightness_contrast_clip.py --view-mode headless
python3 chapters/ch03_color_and_histogram/L1_intro/L1_02_histogram_calc_plot.py --view-mode headless

# 실무 실습
python3 chapters/ch03_color_and_histogram/L2_practice/L2_01_lowlight_clahe_enhancer.py --clip-limit 2.5
python3 chapters/ch03_color_and_histogram/L2_practice/L2_02_hsv_color_inspector.py --target red
```

## 심화 과제

1. `L2_01_lowlight_clahe_enhancer.py`에서 `clipLimit`(1.0, 2.5, 4.0)과 `tileGridSize`((4, 4), (8, 8), (16, 16))를 스윕하여 어두운 영역 평균 밝기(mean)와 표준편차(std)가 가장 균형 잡힌 조합을 보고하세요.
2. `L2_02_hsv_color_inspector.py`에 커스텀 색상(예: 청록색/보라색) 범위를 추가하고, 조명 변화(`gamma=0.6`, `gamma=1.4`)에서 검출 면적 유지율을 비교하세요.

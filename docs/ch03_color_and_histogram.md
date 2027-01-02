# Chapter 03 해설: 컬러 공간 변환과 히스토그램 보정

> 상위 허브: [learn_opencv README](../README.md) | 실습 폴더: [chapters/ch03_color_and_histogram](../chapters/ch03_color_and_histogram/README.md)

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **`convertScaleAbs` · 히스토그램** | `uint8` 오버플로우 반전 방지·쏠림 진단 (야간 설비 전처리) | 단순 가감산 래핑 버그 → 포화 연산 + 채널 분포 정량 점검 | 전역 선형 보정은 역광·암부 동시 해결 불가 |
| **`LAB` L채널 `CLAHE`** | 역광·저조도 라인 부품 대비 복원 (외관 검사·문서 보정) | 전역 HE 과포화·색 왜곡 → 밝기 채널만 타일 대비 제한 보정 | `clipLimit` 과다 시 노이즈 증폭 → **Ch.04 필터링** 연계 |
| **`HSV inRange` 마스킹** | 조도 변화에 강건한 컬러 마커 판정 (부품 컬러코드·선별) | RGB 임계값의 그림자 취약 → `H` 색조 중심·Red 2구간 래핑 | 무채색·강한 광택 오탐 가능 → 채도 하한·모폴로지 보완 |

## 1. 학습 목표

- `uint8` 픽셀 산술 연산에서 발생하는 오버플로우(랩어라운드)를 이해하고 `cv2.convertScaleAbs` / `np.clip`을 올바르게 선택한다.
- `cv2.calcHist`로 채널별 밝기 분포를 정량화하고 역광·저조도 편향을 진단한다.
- 전역 히스토그램 평활화(Global HE)와 국소 적응 평활화(CLAHE)의 차이를 비교하고, LAB L-채널 기반 색 왜곡 최소화 보정을 구현한다.
- HSV 색공간의 H(0~179) 특성을 이용해 Red 양단 래핑을 포함한 강건한 색상 마스킹 검사기를 설계한다.

## 2. 핵심 개념 정리

```mermaid
flowchart LR
    RAW["BGR 원본"] --> CHECK["히스토그램 진단"]
    CHECK --> LAB["LAB L채널 CLAHE"]
    LAB --> HSV["BGR -> HSV 변환"]
    HSV --> MASK["inRange + 모폴로지 정제"]
    MASK --> QA["색상 마커 PASS/MISSING 판정"]
```

| 기법 | 장점 | 주의점 | 권장 사용처 |
| :--- | :--- | :--- | :--- |
| `cv2.convertScaleAbs` | C++ 최적화된 포화 연산 | 소수점 반올림 후 절대값 처리 | 실시간 밝기·명암비 조절 |
| `cv2.equalizeHist` | 단일 함수로 전역 대비 극대화 | 역광 영역 과포화·배경 노이즈 증폭 | 밝기 분포가 좁은 단순 흑백 영상 |
| `CLAHE (LAB L채널)` | 색조 왜곡 최소화, 국소 디테일 복원 | `clipLimit` 과도 시 입자감 증가 | 저조도·역광 컬러 검사 영상 |
| `HSV inRange` | 조명 밝기(V)와 색상(H) 분리 | OpenCV H 범위 0~179(Red 2구간) | 컬러 캡·라벨·마커 유무 검사 |

## 3. 실습 매핑

- [L1_01_brightness_contrast_clip.py](../chapters/ch03_color_and_histogram/L1_intro/L1_01_brightness_contrast_clip.py)
- [L1_02_histogram_calc_plot.py](../chapters/ch03_color_and_histogram/L1_intro/L1_02_histogram_calc_plot.py)
- [L1_03_he_and_clahe.py](../chapters/ch03_color_and_histogram/L1_intro/L1_03_he_and_clahe.py)
- [L1_04_hsv_lab_conversion.py](../chapters/ch03_color_and_histogram/L1_intro/L1_04_hsv_lab_conversion.py)
- [L1_05_hsv_inrange_masking.py](../chapters/ch03_color_and_histogram/L1_intro/L1_05_hsv_inrange_masking.py)
- [L2_01_lowlight_clahe_enhancer.py](../chapters/ch03_color_and_histogram/L2_practice/L2_01_lowlight_clahe_enhancer.py)
- [L2_02_hsv_color_inspector.py](../chapters/ch03_color_and_histogram/L2_practice/L2_02_hsv_color_inspector.py)

## 4. 트러블슈팅 체크리스트

- Red 색상이 절반만 잡히는 경우: `H=[0,10]`과 `H=[170,179]` 두 구간을 `cv2.bitwise_or`로 결합했는지 확인합니다.
- Headless 환경에서 Matplotlib가 멈추는 경우: `pyplot` import 이전에 `matplotlib.use("Agg")`를 선언합니다.
- 저조도에서 채도(S)가 낮아지는 경우: `--apply-clahe` 옵션을 켜고 `--min-area`를 부품 크기에 맞게 조정합니다.

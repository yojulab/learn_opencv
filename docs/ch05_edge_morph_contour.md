# Chapter 05 해설: 에지 검출·모폴로지·윤곽선 및 결함 탐지

> 상위 허브: [learn_opencv README](../README.md) | 실습 폴더: [chapters/ch05_edge_morph_contour](../chapters/ch05_edge_morph_contour/README.md)

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **`Canny` · 모폴로지 정제** | 끊김 적은 외곽 추출·마스크 잡티 제거 (치수·결함 후처리) | 미분 에지의 잡음·이진화 구멍 → 이중 임계값·Opening/Closing | 커널 과다 시 미세 스크래치 소실, 조도 민감 |
| **컨투어 · `minAreaRect`** | 부품 자동 계수·회전 정렬 ROI (반도체·외관 부품 추출) | 마스크 픽셀만으로 위치·각도 파악 불가 → 계층 윤곽선·회전 박스 | 겹침 객체 분리 한계, 고정 배경 가정 |
| **`absdiff` 차영상 결함 탐지** | 정상 기준 대비 스크래치·찍힘 검출 (외관 품질 검사) | 단순 임계값은 정상 패턴과 결함 혼동 → 기준 차분·면적 필터 | 위치 오차·조명 변화 시 오탐 → **Ch.06 비디오·MOG2** |

## 1. 학습 목표

- Sobel 1차 미분과 Laplacian 2차 미분에서 `CV_32F` 부동소수 정밀도를 사용해야 하는 이유를 설명한다.
- Canny 히스테리시스 임계값 쌍(`t1`, `t2`)과 사전 가우시안 블러가 에지 연속성에 미치는 영향을 분석한다.
- 모폴로지 연산(Erosion, Dilation, Opening, Closing)으로 마스크 노이즈와 구멍을 정제한다.
- `findContours`의 계층(`RETR_TREE` vs `RETR_EXTERNAL`)과 `boundingRect` vs `minAreaRect`의 차이를 실무 ROI/결함 탐지에 적용한다.

## 2. 핵심 개념 정리

```mermaid
flowchart LR
    EDGE["Sobel / Laplacian / Canny"] --> MORPH["Opening / Closing 정제"]
    MORPH --> CNT["findContours + 면적 필터"]
    CNT --> ROI["boundingRect / minAreaRect"]
    ROI --> QA["자동 ROI 크롭 & absdiff 결함 판정"]
```

| 기법 | 목적 | 핵심 파라미터 | 주의점 |
| :--- | :--- | :--- | :--- |
| `cv2.Sobel` / `Laplacian` | 밝기 변화율(에지 방향·세기) | `CV_32F`, `ksize` | `uint8` 사용 시 음수 기울기 손실 |
| `cv2.Canny` | 얇고 연결된 이진 에지 맵 | `threshold1`, `threshold2` | 보통 1:2 ~ 1:3 비율 권장 |
| `MORPH_OPEN` / `CLOSE` | 점 노이즈 제거 / 내부 구멍 메움 | `getStructuringElement`, 크기 | 과도한 반복 시 미세 결함 소실 |
| `cv2.findContours` | 객체 경계 및 계층 트리 추출 | `RETR_EXTERNAL`, `RETR_TREE` | 입력 마스크가 이진화되어 있어야 함 |
| `cv2.absdiff` | 기준 정상 영상 대비 변화 영역 탐지 | `diff_thresh`, `min_area` | 두 영상의 위치 정렬이 선행 필수 |

## 3. 실습 매핑

- [L1_01_sobel_laplacian_grad.py](../chapters/ch05_edge_morph_contour/L1_intro/L1_01_sobel_laplacian_grad.py)
- [L1_02_canny_edge_detector.py](../chapters/ch05_edge_morph_contour/L1_intro/L1_02_canny_edge_detector.py)
- [L1_03_morphology_erode_dilate.py](../chapters/ch05_edge_morph_contour/L1_intro/L1_03_morphology_erode_dilate.py)
- [L1_04_contours_hierarchy.py](../chapters/ch05_edge_morph_contour/L1_intro/L1_04_contours_hierarchy.py)
- [L1_05_bounding_minarearect.py](../chapters/ch05_edge_morph_contour/L1_intro/L1_05_bounding_minarearect.py)
- [L2_01_part_contour_roi_pipeline.py](../chapters/ch05_edge_morph_contour/L2_practice/L2_01_part_contour_roi_pipeline.py)
- [L2_02_reference_diff_defect.py](../chapters/ch05_edge_morph_contour/L2_practice/L2_02_reference_diff_defect.py)

## 4. 트러블슈팅 체크리스트

- 기울기 이미지가 절반만 검게 보이는 경우: `Sobel`/`Laplacian`의 `ddepth`를 `cv2.CV_32F`로 두고 `cv2.convertScaleAbs`로 변환합니다.
- 차영상(`absdiff`)에서 전체 외곽선이 거짓 결함으로 검출되는 경우: 블러 커널을 키우거나 미세 정렬(Homography/ECC) 후 차영상을 수행합니다.

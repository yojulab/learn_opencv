# ch02 교안: 기하 변환 & ROI 파이프라인

> 상위 허브: [learn_opencv](../README.md) · 실습 폴더: [ch02_geometry_and_roi](../chapters/ch02_geometry_and_roi/README.md)

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **방향별 리사이즈 보간법** | 축소 모아레 방지·확대 선명도 유지 (모델 입력·결함 확대) | 단일 `LINEAR` 고정 시 계단/흐림 → `AREA`/`CUBIC` 목적별 선택 | 강제 비율 리사이즈 왜곡은 **Ch.07 Letterbox**로 보완 |
| **4점 Homography 정면 보정** | 기울어진 계기판·문서 정면화 (OCR·게이지 판독) | 회전·크롭만으로 원근 사다리꼴 미해결 → `warpPerspective` 보정 | 곡면/렌즈 왜곡 미해결, 꼭짓점 순서(TL→TR→BR→BL) 필수 |
| **JSON 템플릿 멀티 ROI** | Headless 배치 고정 영역 재현 추출 (라인 다영역 검사) | 마우스 `selectROI()` 서버 블로킹 → 선언형 JSON 좌표 로드 | 위치 변동·역광 저조도 미해결 → **Ch.03 색·Ch.05 윤곽선** |

## 1. 학습 목표

- 축소(`INTER_AREA`), 일반 리사이즈(`INTER_LINEAR`), 확대(`INTER_CUBIC`) 보간법의 특성을 비교하고 목적에 맞게 선택한다.
- 슬라이싱 크롭, 반전, 회전, 아핀(3점), 투시 호모그래피(4점) 변환의 행렬 크기와 보존 성질을 구분한다.
- GUI 환경의 마우스 `cv2.selectROI()`와 Headless 배치 환경의 JSON 좌표 템플릿 로드를 상황에 따라 분기한다.

## 2. 변환 계층 구조

```mermaid
flowchart LR
    A["이동 / 회전 / 스케일"] --> B["아핀 변환 (3점, 2x3)"]
    B --> C["투시 변환 (4점, 3x3)"]
    C --> D["정면 보정 ROI 추출"]
```

## 3. 기하 변환 비교 표

| 변환 | OpenCV 함수 | 필요 대응점 | 행렬 크기 | 보존 성질 | 대표 활용 |
| :--- | :--- | :---: | :---: | :--- | :--- |
| 회전·스케일 | `getRotationMatrix2D` + `warpAffine` | 중심+각도 | `2x3` | 각도·거리 비율 | 정렬, 데이터 증강 |
| 아핀(Affine) | `getAffineTransform` + `warpAffine` | 3쌍 | `2x3` | 직선·평행선 | 기울기·전단 보정 |
| 투시(Perspective) | `getPerspectiveTransform` + `warpPerspective` | 4쌍 | `3x3` | 직선(원근 해제) | 계기판·문서 정면 보정 |

## 4. 보간법 선택 기준

| 보간법 | 권장 상황 | 특징 |
| :--- | :--- | :--- |
| `cv2.INTER_AREA` | 이미지 **축소** | 픽셀 영역 평균화로 모아레·에일리어싱 억제 |
| `cv2.INTER_LINEAR` | 일반 **실시간 리사이즈** | 속도와 품질의 균형이 우수함 (기본값) |
| `cv2.INTER_CUBIC` | 이미지 **확대** | 주변 4x4 보간으로 경계가 부드럽고 선명함 |

## 5. 실습 체크리스트

- [ ] `L1_01_resize_interpolations.py`: 라운드트립 MAE 비교 및 확대 ROI 육안 점검
- [ ] `L1_02_crop_flip_rotate.py`: `.copy()` 유무에 따른 원본 보호 이해
- [ ] `L1_03_affine_transform.py`: 3점 대응으로 평행선 보존 확인
- [ ] `L1_04_perspective_homography.py`: 4점 TL→TR→BR→BL 순서로 정면 보정
- [ ] `L1_05_roi_mouse_vs_config.py`: `selectROI` GUI 가드 및 JSON 폴백 확인
- [ ] `L2_01_panel_perspective_rectifier.py`: `tilted_panel.png` 보정 패널 및 JSON 리포트 생성
- [ ] `L2_02_batch_roi_cropper.py`: `roi_templates.json` 기반 멀티 ROI 컨택트 시트 생성

## 6. 심화 과제 & 참고

- 심화 과제 및 면접 질문은 [ch02 README](../chapters/ch02_geometry_and_roi/README.md)를 확인하세요.
- 오류 해결: [troubleshooting_opencv.md](./troubleshooting_opencv.md)

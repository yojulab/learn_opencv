# ch02. 기하 변환 & ROI 파이프라인

> 상위 허브: [learn_opencv](../../README.md) · 교안 문서: [ch02 교안](../../docs/ch02_geometry_and_roi.md) · 환경 설정: [Head vs Headless](../../docs/head_vs_headless_setup.md)

리사이즈 보간법, 크롭·회전·아핀·투시(호모그래피) 변환을 이해하고, GUI 환경의 마우스 `selectROI`와 Headless 환경의 JSON 템플릿 기반 일괄 ROI 크롭을 모두 구현합니다.

```mermaid
flowchart LR
    A["1. 현장 문제"] --> B["2. L1 원리"]
    B --> C["3. L2 실무"]
    C --> D["4. 트러블슈팅"]
    D --> E["5. 심화 과제 & 면접"]
```

## 1. 현장 문제

- **보간법 오사용**: 축소 시 `INTER_NEAREST`/`INTER_LINEAR`로 에일리어싱이 생기거나 확대 시 계단 현상으로 미세 결함이 뭉개지는 문제.
- **기울어진 계기판/문서**: 카메라 설치 각도로 인해 OCR·게이지 판독 정확도가 급락해 정면 보정(Homography)이 필요한 상황.
- **ROI 수동 지정 한계**: Headless 배치 파이프라인에서는 `cv2.selectROI()` 마우스 창을 열 수 없어 재현 가능한 JSON 좌표 설정이 필수적임.

### 왜 배우는가 · 현업 적용 예시 · 이전 한계와 해결

| 기법/기능 | 사용 이유 & 업무 예시 | 이전 방식의 한계 → 해결점 | 부족한 점(주의/보완) |
| :--- | :--- | :--- | :--- |
| **리사이즈 보간법 (`AREA`/`CUBIC`)** | 축소 시 모아레 방지, 확대 시 미세 선명도 유지 (모델 입력 변환·결함 확대) | 단일 기본 보간법(`LINEAR`)만 쓰면 축소 계단·확대 흐림 → 방향별 최적 보간 선택 | 비율 무시 강제 리사이즈는 객체 왜곡 유발 → **Ch.07 Letterbox**로 보완 |
| **아핀·투시 변환 (4점 Homography)** | 기울어진 계기판·문서·라벨 정면화 (설비 게이지 판독·OCR 전처리) | 회전·크롭만으로 사다리꼴 원근 왜곡 해소 불가 → 4점 대응 `warpPerspective` 정면 보정 | 꼭짓점 순서(TL→TR→BR→BL) 오류 시 꼬임, 곡면·렌즈 왜곡은 미해결 |
| **JSON 템플릿 멀티 ROI** | 서버·CI 환경에서 고정 검사 구역 재현 추출 (라인 부품 다영역 검사) | 마우스 `selectROI()`는 무인 환경에서 블로킹 → `roi_templates.json` 선언형 크롭 | 카메라 위치가 흔들리거나 제품이 이동하면 오차 발생 → **Ch.05 윤곽선 검출** 연계 |

## 2. 학습 구성 (`[L1]` 원리 → `[L2]` 실무)

| 단계 | 디렉터리 | 파일 | 핵심 내용 |
| :---: | :--- | :--- | :--- |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_01_resize_interpolations.py` | `INTER_AREA` / `INTER_LINEAR` / `INTER_CUBIC` 비교 |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_02_crop_flip_rotate.py` | 슬라이싱 크롭, 반전, `getRotationMatrix2D` + `warpAffine` |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_03_affine_transform.py` | 3점 `getAffineTransform` + `warpAffine` |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_04_perspective_homography.py` | 4점 `getPerspectiveTransform` + `warpPerspective` |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_05_roi_mouse_vs_config.py` | Head `selectROI` vs Headless JSON 템플릿 로드 |
| `[L2]` | [L2_practice](./L2_practice/README.md) | `L2_01_panel_perspective_rectifier.py` | `tilted_panel.png` 정면 보정 + 전/후 비교 패널 |
| `[L2]` | [L2_practice](./L2_practice/README.md) | `L2_02_batch_roi_cropper.py` | `roi_templates.json` 멀티 ROI 일괄 크롭 + 컨택트 시트 |

## 3. 트러블슈팅 Top 3

| 증상 | 원인 | 해결 |
| :--- | :--- | :--- |
| 투시 변환 결과가 뒤틀리거나 나비 모양으로 꼬임 | 4개 꼭짓점 순서(TL→TR→BR→BL) 불일치 | 좌표 정렬 함수로 시계 방향 순서 고정 |
| 회전/크롭 시 모서리가 잘리거나 빈 배열 반환 | `warpAffine` 출력 크기 미보정 또는 슬라이스 범위 초과 | `np.clip`으로 이미지 경계 내 좌표 클램핑 |
| `cv2.selectROI()` 호출 후 서버 멈춤 | Headless 환경에서 마우스 GUI 대기 | `has_gui_display()` 가드 후 JSON 템플릿 로드로 분기 |

상세 가이드는 [troubleshooting_opencv.md](../../docs/troubleshooting_opencv.md)를 참고하세요.

## 4. 심화 과제

1. `L2_01_panel_perspective_rectifier.py`에 임의 순서의 4개 꼭짓점을 TL→TR→BR→BL로 자동 정렬하는 `order_quad_points()` 함수를 구현하세요.
2. `L2_02_batch_roi_cropper.py`가 `batch_parts/*.png` 전체에 대해 ROI별 평균 밝기와 크기 메타데이터를 JSON으로 저장하도록 확장하세요.

## 5. 면접 질문 2개

1. **아핀 변환(Affine Transform)과 투시 변환(Perspective/Homography)의 자유도·보존 성질·필요 대응점 개수 차이는 무엇인가요?**
2. **이미지 축소 시 `cv2.INTER_AREA`가, 확대 시 `cv2.INTER_CUBIC`이 선호되는 이유를 설명하세요.**

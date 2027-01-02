# ch01. OpenCV 기초 & Head / Headless 통합 뷰어

> 상위 허브: [learn_opencv](../../README.md) · 교안 문서: [ch01 교안](../../docs/ch01_basics_and_viewer.md) · 환경 설정: [Head vs Headless](../../docs/head_vs_headless_setup.md)

이미지 배열(`ndarray`)의 구조·채널 순서(`BGR`↔`RGB`·`Grayscale`)를 정확히 이해하고, 로컬 GUI(Head)와 서버·Docker·CI(Headless) 환경 어디서나 크래시·블로킹 없이 결과를 시각화·저장하는 공통 뷰어 패턴을 익힙니다.

```mermaid
flowchart LR
    A["1. 현장 문제"] --> B["2. L1 원리"]
    B --> C["3. L2 실무"]
    C --> D["4. 트러블슈팅"]
    D --> E["5. 심화 과제 & 면접"]
```

## 1. 현장 문제

- **채널 반전 사고**: OpenCV로 읽은 `BGR` 이미지를 Matplotlib/Pillow에 그대로 넘겨 붉은 부품이 파랗게 표시되는 버그.
- **서버/Docker 크래시**: GUI 디스플레이가 없는 환경에서 `cv2.imshow()`를 호출해 `namedWindowImpl` 오류 또는 무한 대기로 파이프라인이 멈추는 문제.
- **한글 깨짐 & 품질 누락**: `cv2.putText()`의 한글 `???` 출력, 손상·채널 불일치 이미지가 학습 배치에 유입되는 문제.

## 2. 학습 구성 (`[L1]` 원리 → `[L2]` 실무)

| 단계 | 디렉터리 | 파일 | 핵심 내용 |
| :---: | :--- | :--- | :--- |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_01_imread_shape_dtype.py` | `cv2.imread` 플래그별 `shape(H,W,C)`·`dtype`·메모리 크기 |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_02_bgr_rgb_gray_slicing.py` | `BGR`↔`RGB`, `Grayscale`, 채널 슬라이싱·병합 |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_03_imshow_head_window.py` | `has_gui_display()` 가드 기반 Head 윈도우 패턴 |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_04_headless_imwrite_matplotlib.py` | Headless `cv2.imwrite` + Matplotlib `Agg` 저장 |
| `[L1]` | [L1_intro](./L1_intro/README.md) | `L1_05_draw_shapes_korean_text.py` | 기본 도형 그리기 + Pillow 한글 텍스트 오버레이 |
| `[L2]` | [L2_practice](./L2_practice/README.md) | `L2_01_env_and_viewer_diag.py` | 환경 진단(`diagnose_opencv_env`) + JSON 리포트 |
| `[L2]` | [L2_practice](./L2_practice/README.md) | `L2_02_batch_image_audit.py` | 배치 이미지 해상도·채널·무결성 감사 리포트 |

## 3. 트러블슈팅 Top 3

| 증상 | 원인 | 해결 |
| :--- | :--- | :--- |
| `namedWindowImpl` / `The function is not implemented` | `opencv-python`과 `opencv-python-headless` 동시 설치 충돌 | 하나만 남겨 재설치 (`diagnose_opencv_env()`로 점검) |
| 한글 라벨이 `???`로 깨짐 | `cv2.putText()`는 기본 ASCII 비트맵 폰트만 지원 | `shared.grid_utils.draw_korean_text()`로 Pillow 렌더링 |
| 이미지가 `None`으로 반환됨 | 잘못된 경로·권한 오류 또는 한글 경로 디코딩 이슈 | `path.exists()` 선확인 후 실패 시 `np.fromfile` + `cv2.imdecode` |

상세 가이드는 [troubleshooting_opencv.md](../../docs/troubleshooting_opencv.md)를 참고하세요.

## 4. 심화 과제

1. `L2_02_batch_image_audit.py`에 최소 해상도 기준(`--min-width`, `--min-height`)과 확장자 필터를 추가해 불합격 이미지를 별도 JSON 필드로 분류하세요.
2. `L1_05_draw_shapes_korean_text.py`를 확장해 `lowlight_backlit_part.png`의 4개 컬러 마커 위치에 한글 상태 배지를 자동 배치하세요.

## 5. 면접 질문 2개

1. **OpenCV가 `RGB`가 아닌 `BGR` 채널 순서를 기본으로 사용하는 이유와, PyTorch/Matplotlib 파이프라인 연동 시 주의점은 무엇인가요?**
2. **Docker/CI 환경에서 `opencv-python`과 `opencv-python-headless`가 동시에 설치되었을 때 어떤 문제가 발생하며, 어떻게 예방·진단하나요?**

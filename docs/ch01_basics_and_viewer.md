# ch01 교안: OpenCV 기초 & Head / Headless 통합 뷰어

> 상위 허브: [learn_opencv](../README.md) · 실습 폴더: [ch01_basics_and_viewer](../chapters/ch01_basics_and_viewer/README.md)

## 기술 사용 이유 · 실무 업무 예시 · 한계와 보완

| 기술 / 패턴 | 사용 이유 & 실무 업무 예시 | 이전 방식 한계 → 해결점 | 부족한 점(한계) & 다음 연결 |
| :--- | :--- | :--- | :--- |
| **`BGR↔RGB` · `shape/dtype` 점검** | 모델 입력·리포트 색 반전 방지 (제조 대시보드·데이터 수집) | OpenCV 기본 `BGR`을 그대로 시각화/학습 → 채널 표준화·`nbytes` 확인 | 채널 수 불일치는 `ensure_bgr()` 가드 병행 필요 |
| **Head / Headless 이중 뷰어** | 로컬 GUI와 Docker/CI 충돌 방지 (자동화 파이프라인) | `cv2.imshow()` 직접 호출 시 무인 서버 크래시 → `VIEW_MODE` 자동 분기 | 패키지 혼재 설치는 `diagnose_opencv_env()`로 사전 진단 |
| **Pillow 한글 · 배치 무결성 감사** | 검사 상태 한글 표기·손상 파일 차단 (품질 리포트) | `cv2.putText()` 깨짐·육안 누락 → TrueType 렌더링·JSON 감사 | 기울기·저조도 불량은 미검출 → **Ch.02 기하·Ch.03 명암** |

## 1. 학습 목표

- OpenCV 이미지 배열의 축 순서 `(H, W, C)`, 자료형 `uint8`, 채널 순서 `BGR`을 정확히 구분한다.
- `cv2.imread()` 플래그(`IMREAD_COLOR`, `IMREAD_GRAYSCALE`, `IMREAD_UNCHANGED`)에 따른 메모리 사용량 차이를 계산한다.
- 로컬 GUI(Head)와 Docker/CI(Headless) 환경 모두에서 안전하게 동작하는 `shared.viewer.show_image()` 패턴을 적용한다.
- Pillow 기반 `draw_korean_text()`를 이용해 한글 깨짐 없는 검사 오버레이를 생성한다.

## 2. 핵심 흐름

```mermaid
flowchart LR
    A["cv2.imread (BGR)"] --> B["shape / dtype 검증"]
    B --> C["색공간 변환 / 채널 분리"]
    C --> D["도형 & Pillow 한글 오버레이"]
    D --> E{"has_gui_display()"}
    E -->|True| F["cv2.imshow + imwrite"]
    E -->|False| G["imwrite / Agg 저장"]
```

## 3. API 요약 표

| 함수 / 유틸 | 역할 | 핵심 주의사항 |
| :--- | :--- | :--- |
| `cv2.imread(path, flag)` | 이미지를 NumPy 배열로 로드 | 실패 시 예외 대신 `None` 반환 |
| `cv2.cvtColor(img, code)` | `BGR`↔`RGB`, `Grayscale` 변환 | Matplotlib 표시 전 `COLOR_BGR2RGB` 필수 |
| `shared.viewer.show_image()` | Head/Headless 통합 시각화 | 어떤 환경에서도 파일 저장 보장 및 무블로킹 |
| `shared.viewer.diagnose_opencv_env()` | 패키지 충돌·HighGUI·DISPLAY 진단 | `conflict: True`면 단일 패키지만 유지 |
| `shared.grid_utils.draw_korean_text()` | Pillow 폰트 한글 렌더링 | `cv2.putText()`의 ASCII 한계 보완 |

## 4. 실습 체크리스트

- [ ] `L1_01_imread_shape_dtype.py`: `COLOR` vs `GRAYSCALE`의 `nbytes` 비율(3:1) 확인
- [ ] `L1_02_bgr_rgb_gray_slicing.py`: 슬라이싱 분리 후 `cv2.merge` 복원 일치 확인
- [ ] `L1_03_imshow_head_window.py`: GUI 유무에 따른 Head/Headless 폴백 확인
- [ ] `L1_04_headless_imwrite_matplotlib.py`: `Agg` 백엔드로 BGR vs RGB 비교 그래프 저장
- [ ] `L1_05_draw_shapes_korean_text.py`: 한글 라벨 깨짐 없이 출력 확인
- [ ] `L2_01_env_and_viewer_diag.py`: 환경 진단 JSON 리포트 생성
- [ ] `L2_02_batch_image_audit.py`: 배치 무결성 감사 JSON + Markdown 생성

## 5. 심화 과제 & 참고

- 심화 과제 및 면접 질문은 [ch01 README](../chapters/ch01_basics_and_viewer/README.md)를 확인하세요.
- 환경 설정: [head_vs_headless_setup.md](./head_vs_headless_setup.md)
- 오류 해결: [troubleshooting_opencv.md](./troubleshooting_opencv.md)

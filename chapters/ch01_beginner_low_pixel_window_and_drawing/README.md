# ch01. 픽셀 I/O · 창 제어 · 화소 반전 · 도형/브러시 드로잉 · 다중 격자 병합 (입문자 초)

## 1. 학습 목표
- 이미지 파일(`load_image.jpg`, `lena.png`)을 컬러/흑백으로 읽고 MIME·메타데이터(`shape`, `dtype`, `nbytes`) 확인 및 PNG/JPEG 압축 저장 차이를 검증합니다.
- `book.jpg`의 `(x, y) = (180, 37), (w, h) = (15, 10)` ROI 행렬에 직접 접근해 `255 - roi` 반전 연산을 수행하고 픽셀 단위로 확대 시각화합니다.
- 빈 캔버스에 선·사각형·원·타원·다각형·텍스트와 트랙바 팔레트 배너, 가상 마우스 드래그 브러시 궤적을 그립니다.
- 원본·그레이스케일·가우시안 블러·Canny·팽창·침식 6단계 파이프라인 결과를 `stack_images()` 2×3 격자로 병합해 한눈에 비교합니다.

## 2. 실습 데이터 및 레거시 스크립트 출처
| 레거시 스크립트 (`etc/legacy_scripts/`) | 실습 데이터 (`data/images/`) | 통합된 학습 기능 |
| :--- | :--- | :--- |
| `basic/read_write_image.py`, `file_information.py`, `01.move_window.py` | `load_image.jpg`, `lena.png` | 컬러/흑백 로드, MIME 판별, PNG/JPG 저장, 창 배치 미리보기 |
| `basic/03.pixel_value.py`, `processing/AccessingModifying_Pixels.py` | `book.jpg`, `load_image.jpg` | 화소 직접 수정, `(180,37,15,10)` ROI 행렬 추출 및 `255 - roi` 반전 |
| `basic/DrawingFunctions.py`, `MouseasPaint-Brush*.py`, `TrackbarColorPalette.py` | *(캔버스 생성)* | 6종 기본 도형, R/G/B 트랙바 팔레트 배너, 가상 마우스 브러시 궤적 |
| `basic/JoinMultipleImages.py`, `Gray_Scale_Blur_EdgeDetection_Dialation_Erosion.py` | `lena.png` | 6단계 전처리 파이프라인 및 `stackImages` 2×3 다중 격자 병합 |

## 3. 통합 엔트리포인트 (`01_beginner.py` · `02_expert.py` · `lab_minimal.ipynb`)
| 파일 | 핵심 역할 및 구현 내용 | 실행 명령 |
| :--- | :--- | :--- |
| `01_beginner.py` | `run_beginner()` — 이미지 로드·ROI 반전·기초 도형 캔버스 생성 및 `show_image()` / `plot_and_show_panels()` 시각화 | `python chapters/ch01_beginner_low_pixel_window_and_drawing/01_beginner.py` |
| `02_expert.py` | `run_expert()` — Pydantic 설정(`PixelWindowDrawingConfig`) 기반 전 과정 통합 및 `data/outputs/ch01_expert_overview.png` 저장 | `python chapters/ch01_beginner_low_pixel_window_and_drawing/02_expert.py` |
| `lab_minimal.ipynb` | nbformat v4 4셀 경량 노트북(`exec_module` 전 `sys.modules` 등록 포함)으로 초급·전문가 결과 비교 | Jupyter Notebook / Lab에서 셀 순차 실행 |

## 4. 기능별 독립 실행 스크립트 (`step01` ~ `step04`)
| 파일 | 핵심 기능 및 반환 지표 | 직접 실행 명령 |
| :--- | :--- | :--- |
| `step01_read_write_and_imshow_window.py` | 컬러/흑백 로드, MIME/메타데이터, PNG 무손실 vs JPG(q=90) MAE 비교 및 창 이동 레이아웃 | `python chapters/ch01_beginner_low_pixel_window_and_drawing/step01_read_write_and_imshow_window.py` |
| `step02_pixel_matrix_access_and_invert.py` | 단일 화소 수정, `book.jpg` `(180,37,15,10)` ROI 추출, `255 - roi` 불변식 검증 및 16배 확대 패널 | `python chapters/ch01_beginner_low_pixel_window_and_drawing/step02_pixel_matrix_access_and_invert.py` |
| `step03_drawing_shapes_and_brush_canvas.py` | 6종 도형, 트랙바 R/G/B 팔레트 배너, 가상 마우스 원/사각형 브러시 페인트 캔버스 | `python chapters/ch01_beginner_low_pixel_window_and_drawing/step03_drawing_shapes_and_brush_canvas.py` |
| `step04_stack_multiple_images_grid.py` | 원본·흑백·블러·Canny·팽창·침식 6단계 파이프라인 및 `stack_images()` 2×3 격자 출력 | `python chapters/ch01_beginner_low_pixel_window_and_drawing/step04_stack_multiple_images_grid.py` |

## 5. Windows `cv2.imshow()` X11 안내 및 테스트 실행
- **Windows / WSLg / Docker X11 안내**: `shared/cv_backend.py`의 `show_image()` 및 `plot_and_show_panels()`는 먼저 `data/outputs/`에 PNG를 안전하게 저장한 뒤, Windows VcXsrv(`DISPLAY=host.docker.internal:0.0`) 또는 WSLg(`DISPLAY=:0`) X11 소켓이 열려 있을 때만 `cv2.imshow()` GUI 창을 자동으로 띄웁니다. 헤드리스/pytest 환경에서는 Qt/XCB 충돌 없이 파일 저장 모드로 동작하며, `LECTURE_VISUAL_MODE=off`로 GUI 창 표시를 끌 수 있습니다.
```bash
pytest chapters/ch01_beginner_low_pixel_window_and_drawing/test_ch01.py -v
```

# ch02. 명암비·히스토그램 · 이진화 · 아핀/투시 문서 보정 · 스테레오/QR (입문자 중)

## 1. 학습 목표
- `contrast.jpg`·`licenseplate_01.jpg`에서 명암비 조절, `draw_histo()` 막대 히스토그램 직접 렌더링, 히스토그램 스트레칭 및 CDF 평활화를 익힙니다.
- 그림자 조명이 섞인 `sudoku.jpg`·`book.jpg`에서 전역 임계값(`T=127`), Otsu 자동 임계값, 적응형(Mean/Gaussian) 이진화의 차이를 4분할 비교로 확인합니다.
- `cashreceipt.png` 이동·회전 아핀 변환과 `namecard_01.jpg` 4코너 검출 및 투시 변환(`warpPerspective` / `map_coordinates` 폴백)으로 문서 스캐너 정면 보정을 구현합니다.
- `tsukuba_L.png`·`Tsukuba_R.png` 스테레오 블록 매칭 깊이맵과 `qr_01.png` QR 코드 영역 검출을 실습합니다.

## 2. 실습 데이터 및 레거시 스크립트 출처
| 레거시 스크립트 (`etc/legacy_scripts/`) | 실습 데이터 (`data/images/`) | 통합된 학습 기능 |
| :--- | :--- | :--- |
| `processing/06.contrast.py`, `09.draw_histogram.py`, `11.histogram_stretching.py`, `12.histogram_equalize.py` | `contrast.jpg`, `licenseplate_01.jpg` | 명암비 수식, `draw_histo()` 막대 그래프, 스트레칭·CDF 평활화 |
| `processing/GlobalThresholding.py`, `Otsu’sBinarizationThresholding.py`, `AdaptiveThresholding.py` | `sudoku.jpg`, `book.jpg` | 전역 `T=127`, Otsu 분산 최대화, Adaptive Mean/Gaussian 4분할 |
| `processing/ShiftingRotatingImage.py`, `AffinePerspectiveTransformations.py`, `detection/CreateDocumentWithScanner.py` | `namecard_01.jpg`, `cashreceipt.png` | 2×3 아핀 회전·이동 및 4코너 `reorder` + 3×3 투시 보정 |
| `basic/DepthMapfromStereoImages.py`, `detection/15 QR codes detector and recognizer.py` | `tsukuba_L.png`, `Tsukuba_R.png`, `qr_01.png` | StereoBM/SAD 시차 깊이맵 및 QRCodeDetector/1:1:3:1:1 파인더 검출 |

## 3. 통합 엔트리포인트 (`01_beginner.py` · `02_expert.py` · `lab_minimal.ipynb`)
| 파일 | 핵심 역할 및 구현 내용 | 실행 명령 |
| :--- | :--- | :--- |
| `01_beginner.py` | `run_beginner()` — 명암비 강조, `sudoku.jpg` Otsu/Adaptive 비교, Tsukuba 시차맵 계산 및 시각화 | `python chapters/ch02_beginner_mid_processing_transform_and_stereo/01_beginner.py` |
| `02_expert.py` | `run_expert()` — Pydantic 설정(`ProcessingStereoConfig`) 기반 전 단계 통합 및 `data/outputs/ch02_expert_overview.png` 저장 | `python chapters/ch02_beginner_mid_processing_transform_and_stereo/02_expert.py` |
| `lab_minimal.ipynb` | nbformat v4 4셀 경량 노트북(`exec_module` 전 `sys.modules` 등록 포함)으로 초급·전문가 결과 비교 | Jupyter Notebook / Lab에서 셀 순차 실행 |

## 4. 기능별 독립 실행 스크립트 (`step01` ~ `step04`)
| 파일 | 핵심 기능 및 반환 지표 | 직접 실행 명령 |
| :--- | :--- | :--- |
| `step01_contrast_and_opencv_histogram.py` | `contrast.jpg`·`licenseplate_01.jpg` 명암비 조절, `draw_histo()` 렌더링, 스트레칭/평활화 MAE 비교 | `python chapters/ch02_beginner_mid_processing_transform_and_stereo/step01_contrast_and_opencv_histogram.py` |
| `step02_global_otsu_adaptive_threshold.py` | `sudoku.jpg`·`book.jpg` 그림자 아래 Global vs Otsu vs Adaptive Mean/Gaussian 4분할 시각화 | `python chapters/ch02_beginner_mid_processing_transform_and_stereo/step02_global_otsu_adaptive_threshold.py` |
| `step03_affine_and_document_scanner_warp.py` | `cashreceipt.png` 아핀 변환 및 `namecard_01.jpg` 4코너 투시 변환 정면 문서 보정 | `python chapters/ch02_beginner_mid_processing_transform_and_stereo/step03_affine_and_document_scanner_warp.py` |
| `step04_stereo_disparity_and_qr_detect.py` | `tsukuba_L.png`·`Tsukuba_R.png` 스테레오 깊이맵 및 `qr_01.png` QR 코드 검출·크롭 시각화 | `python chapters/ch02_beginner_mid_processing_transform_and_stereo/step04_stereo_disparity_and_qr_detect.py` |

## 5. Windows `cv2.imshow()` X11 안내 및 테스트 실행
- **Windows / WSLg / Docker X11 안내**: `shared/cv_backend.py`의 `show_image()` 및 `plot_and_show_panels()`는 먼저 `data/outputs/`에 PNG를 저장한 뒤, Windows VcXsrv(`DISPLAY=host.docker.internal:0.0`) 또는 WSLg(`DISPLAY=:0`) X11 서버가 연결되어 있을 때만 `cv2.imshow()` 창을 표시합니다. 헤드리스/pytest 실행 시에는 Qt/XCB 충돌 없이 파일 저장 모드로 안전하게 동작하며, `LECTURE_VISUAL_MODE=off`로 GUI 창 표시를 끌 수 있습니다.
```bash
pytest chapters/ch02_beginner_mid_processing_transform_and_stereo/test_ch02.py -v
```

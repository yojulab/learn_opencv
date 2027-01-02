# ch00. OpenCV Mat · ROI · Bitwise 합성 · 비디오 스트림 (입문 기초 1)

## 1. 학습 목표
- OpenCV `Mat`(NumPy `ndarray`)의 `shape`/`dtype`/BGR↔RGB 채널 구조를 실제 이미지(`lena.png`, `opencv_logo.png`)로 이해합니다.
- ROI 슬라이싱, 보간법(`INTER_NEAREST` vs `INTER_LINEAR`), 도형/텍스트 드로잉, Bitwise 마스크 합성(`bitwise_and`/`or`/`xor`/`not`)을 익힙니다.
- `cv2.VideoCapture`(`data/videos/roadway_01.mp4`)로 영상 스트림 속성(FPS, 해상도, 총 프레임 수)과 대표 키프레임을 추출합니다.

## 2. 실습 데이터 (`data/`)
| 경로 | 설명 |
| :--- | :--- |
| `data/images/lena.png` | 채널·ROI·보간법·오버레이 기본 실습 이미지 |
| `data/images/opencv_logo.png` | Bitwise 마스크 합성용 로고 이미지 |
| `data/videos/roadway_01.mp4` | 스트림 속성 추출·키프레임 샘플링용 도로 주행 영상 |

## 3. 고전/기초 vs 심화/실무 및 타 저장소 상호 연계
| 구분 | 본 챕터(`learn_opencv/ch00`) | 연계 저장소(`learn_computervision/ch00`~`ch01`) |
| :--- | :--- | :--- |
| **핵심 내용** | OpenCV `Mat` I/O, ROI, 도형, Bitwise 로고 합성, 비디오 스트림 | 휘도 형성($I=L\times R$), 표본화/양자화, 합성곱 커널, 색공간/CLAHE/이진화 |
| **다음 단계** | [`ch04_classic_contour_cascade_and_hsv_tracking`](../ch04_classic_contour_cascade_and_hsv_tracking/README.md) | `ch02_classic_edge_morphology_homography` |

## 4. 초급 / 전문가 코드 설명
- **`01_beginner.py`**: `lena.png`의 RGB/BGR 채널 차이, `07.bitwise_op.py` 기반 AND/OR/XOR 픽셀 수, `roadway_01.mp4` 스트림 속성을 최소 코드로 확인합니다.
- **`02_expert.py`**: Pydantic 설정(`MatStreamConfig`)으로 `INTER_NEAREST` vs `INTER_LINEAR` MAE를 비교하고, `opencv_logo.png` Bitwise 합성(`08.bitwise_overlap.py`)과 ROI 주석 오버레이, 키프레임 추출 결과를 `data/outputs/ch00_opencv_mat_bitwise_grid.png`로 저장합니다.
- **`lab_minimal.ipynb`**: 4셀 경량 노트북으로 입문·전문가 실행 결과를 나란히 확인합니다.

## 5. 기능별 독립 실행 스크립트 (`step01` ~ `step04`)
| 파일 | 핵심 기능 | 직접 실행 명령 |
| :--- | :--- | :--- |
| `step01_mat_channels_and_roi.py` | `lena.png` Mat 메모리 구조, RGB↔BGR 채널 순서, 중앙 ROI 슬라이싱 | `python chapters/ch03_beginner_high_mat_bitwise_and_stream/step01_mat_channels_and_roi.py` |
| `step02_resize_interpolation_drawing.py` | `INTER_NEAREST` vs `INTER_LINEAR` 보간법 MAE 비교 및 도형·텍스트 주석 드로잉 | `python chapters/ch03_beginner_high_mat_bitwise_and_stream/step02_resize_interpolation_drawing.py` |
| `step03_bitwise_mask_compositing.py` | `opencv_logo.png` 배경 밝기 자동 판별 마스크 생성 및 Bitwise 무손실 로고 합성 | `python chapters/ch03_beginner_high_mat_bitwise_and_stream/step03_bitwise_mask_compositing.py` |
| `step04_video_stream_keyframes.py` | `roadway_01.mp4` FPS·해상도·프레임 수 추출 및 키프레임 밝기 통계 | `python chapters/ch03_beginner_high_mat_bitwise_and_stream/step04_video_stream_keyframes.py` |

## 6. Docker & 로컬 실행 방법
```bash
python chapters/ch03_beginner_high_mat_bitwise_and_stream/01_beginner.py
python chapters/ch03_beginner_high_mat_bitwise_and_stream/02_expert.py
pytest chapters/ch03_beginner_high_mat_bitwise_and_stream/test_ch00.py -v

# 파트 공통 Docker 컨테이너 (part2_dl_app, 실제 cv2 사용)
docker exec -w /apps/learn_opencv part2_dl_app pytest chapters/ch03_beginner_high_mat_bitwise_and_stream/test_ch00.py -v
```

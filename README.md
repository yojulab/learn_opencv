# learn_opencv — Part 2-4. 객체인식 & 트래킹

> **입문자 초(`ch01`) → 입문자 중(`ch02`) → 입문자 상(`ch03`, 구 `ch00`) → Stage A 고전(`ch04`~`ch06`) → Stage B 최신(`ch07`~`ch08`)** 순서로 구성된 실습 저장소입니다.  
> 모든 챕터는 `ch01_*`부터 시작하며, 기존 `01_beginner.py`·`02_expert.py`·`lab_minimal.ipynb`와 함께 **챕터별 4개의 세부 기능 단독 실행 파일(`step01_*.py` ~ `step04_*.py`, 한글 상세 주석 + `cv2.imshow()`/`matplotlib` 시각화)**을 제공합니다.

## 1. 표준 폴더 구조

```text
learn_opencv/
├── .env.example
├── .gitignore
├── .vscode/              # settings.json, extensions.json, launch.json
├── README.md
├── pyproject.toml
├── requirements.txt      # opencv-python>=4.10,<5.0 + matplotlib>=3.8 포함
├── chapters/             # ch01(초) -> ch02(중) -> ch03(상) -> ch04~ch06(고전) -> ch07~ch08(최신)
├── data/                 # images/(33장), videos/(8개), haar_cascades/(4개), sequences/, poses/, outputs/
├── dockers/              # 파트 공통 Docker 스택 (part2_dl_app, procps + OpenGL/X11 GUI 지원)
├── shared/               # env_config.py, cv_backend.py(show_image/plot_and_show_panels), lecture_data.py
└── etc/                  # legacy_scripts/, machine_learning/, with_IOT/, networks/, ownhaar/, legacy_datasets/, scratch/
```

## 2. 커리큘럼 구성 (8개 챕터 × 4개 세부 기능 = 32개 `step*.py`)

| 단계 | 번호 | 디렉터리 | 핵심 주제 | 주요 입력 자산 (`data/`) |
| :---: | :---: | :--- | :--- | :--- |
| **입문자 초** | `ch01` | [ch01_beginner_low_pixel_window_and_drawing](./chapters/ch01_beginner_low_pixel_window_and_drawing/README.md) | `read_write_image`, `imshow` 윈도우 제어, `book.jpg` ROI 행렬 반전, 브러시 캔버스, `stackImages` 2×3 격자 (`legacy_scripts/basic/` 통합) | `images/{load_image.jpg,lena.png,book.jpg}` |
| **입문자 중** | `ch02` | [ch02_beginner_mid_processing_transform_and_stereo](./chapters/ch02_beginner_mid_processing_transform_and_stereo/README.md) | 명암비/히스토그램(`draw_histo`), 전역·Otsu·적응형 이진화, 아핀/문서 스캐너 투시 변환, 스테레오 깊이맵·QR 코드 (`processing/`+`basic/`+`detection/` 통합) | `images/{contrast.jpg,sudoku.jpg,namecard_01.jpg,tsukuba_L.png,qr_01.png}` |
| **입문자 상** | `ch03` | [ch03_beginner_high_mat_bitwise_and_stream](./chapters/ch03_beginner_high_mat_bitwise_and_stream/README.md) | `Mat`/채널, ROI, 보간법, 도형/텍스트, Bitwise 로고 합성, 비디오 스트림 *(구 `ch00` 내용 유지)* | `images/{lena.png,opencv_logo.png}`, `videos/roadway_01.mp4` |
| **Stage A (고전)** | `ch04` | [ch04_classic_contour_cascade_and_hsv_tracking](./chapters/ch04_classic_contour_cascade_and_hsv_tracking/README.md) | Contour 도형 분류, 도로 차선 ROI+`HoughLinesP`, Haar Cascade 얼굴 검출, HSV/CamShift 단일 추적 | `images/{shapes.png,faces.jpg}`, `haar_cascades/*.xml`, `sequences/conveyor_mot_frames.npz` |
| **Stage A (고전)** | `ch05` | [ch05_classic_motion_kalman_sort](./chapters/ch05_classic_motion_kalman_sort/README.md) | 적응형 배경 차분, Lucas-Kanade 광학 흐름, 칼만 필터, 헝가리안 IoU SORT | `sequences/conveyor_mot_frames.npz`, `sequences/mot_detections_and_gt.json` |
| **Stage A (고전)** | `ch06` | [ch06_classic_appearance_roi_mota](./chapters/ch06_classic_appearance_roi_mota/README.md) | 외관 매칭(Color Hist+HOG), 마할라노비스, Two-Stream, 멀티스레드 큐, CCW/ROI/MOTA | `sequences/conveyor_mot_frames.npz`, `sequences/mot_detections_and_gt.json` |
| **Stage B (최신)** | `ch07` | [ch07_modern_bytetrack_botsort](./chapters/ch07_modern_bytetrack_botsort/README.md) | ByteTrack(2단계), BoT-SORT(Affine CMC + Re-ID), OC-SORT 비교 | `sequences/mot_detections_and_gt.json` |
| **Stage B (최신)** | `ch08` | [ch08_modern_pose_hota_async_pipeline](./chapters/ch08_modern_pose_hota_async_pipeline/README.md) | 17관절 낙상/침입 감지, 시공간 어텐션, IDF1/HOTA, Cross-Cam Re-ID, asyncio 큐 | `poses/worker_keypoints_seq.json` |

## 3. Windows OS에서 `cv2.imshow()` · `matplotlib` 시각화 사용법

- Part 2 공통 컨테이너(`part2_dl_app`)에는 **`procps`**(Antigravity IDE 연동), **`libgl1`, `libglib2.0-0`, `libsm6`, `libxext6`, `libxrender1`, X11/XCB**, **`opencv-python`**, **`matplotlib`**가 기본 설치되어 있습니다.
- Windows에서 **VcXsrv(XLaunch)** 실행 시 `Disable access control` 체크 후 기본값(`DISPLAY=host.docker.internal:0.0`)으로 바로 `cv2.imshow()` 창을 볼 수 있으며, X 서버가 꺼져 있으면 크래시 없이 `data/outputs/*.png`로 저장됩니다.
- 상세 설정: [`dockers/README.md`](./dockers/README.md)

## 4. 설치 및 실행 가이드

```bash
# 개별 세부 기능 실행 (PYTHONPATH 불필요)
python chapters/ch01_beginner_low_pixel_window_and_drawing/step04_stack_multiple_images_grid.py
python chapters/ch02_beginner_mid_processing_transform_and_stereo/step04_stereo_disparity_and_qr_detect.py
python chapters/ch04_classic_contour_cascade_and_hsv_tracking/02_expert.py

# 전체 회귀 테스트
pytest chapters -v

# PART2 공통 컨테이너 (part2_dl_app)
cd dockers
./run.sh clone learn_opencv
./run.sh test learn_opencv
```

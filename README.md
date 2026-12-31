# learn_opencv — Part 2-4. 객체인식 & 트래킹

> **입문 기초(`ch00`~`ch01`) → 고전 MOT(`ch02`~`ch03`) → 최신 실무 MOT/포즈(`ch04`~`ch05`)** 순서로 구성된 실습 저장소입니다.  
> 기존 `datas/`, `basic/`, `processing/`, `detection/`의 핵심 자산과 코드를 표준 폴더(`data/`, `chapters/`, `etc/`)로 재정비하여, **`part2_dl_app` 컨테이너와 로컬 환경 모두에서 즉시 실행**되도록 구성했습니다.

## 1. 표준 폴더 구조

```text
learn_opencv/
├── .env.example
├── .gitignore
├── .vscode/              # settings.json, extensions.json, launch.json
├── README.md
├── pyproject.toml
├── requirements.txt      # pip/uv 설치용 의존성 목록
├── chapters/             # ch00~ch01(입문 기초) -> ch02~ch03(고전) -> ch04~ch05(최신)
├── data/                 # images/(33장), videos/(8개), haar_cascades/(4개), sequences/, poses/, outputs/
├── dockers/              # 파트 공통 Docker 스택 (part2_dl_app)
├── shared/               # env_config.py, cv_backend.py, lecture_data.py
└── etc/                  # legacy_scripts/, machine_learning/, with_IOT/, networks/, ownhaar/, legacy_datasets/, scratch/
```

## 2. 전체 파이프라인 아키텍처

```mermaid
flowchart LR
    C0["ch00 (입문 1): Mat·ROI·Bitwise·VideoCapture"] --> C1["ch01 (입문 2): Contour·차선·Haar·HSV/CamShift"]
    C1 --> C2["ch02: Motion & SORT (BG Sub / LK / Kalman)"]
    C2 --> C3["ch03: Appearance & ROI (Hist+HOG / Thread / MOTA)"]
    C3 --> C4["ch04: Modern MOT (ByteTrack / BoT-SORT / OC-SORT)"]
    C4 --> C5["ch05: Pose, HOTA & Async (Action / Cross-Cam / JSONL)"]
    CV00["learn_computervision/ch00~ch02"] -. "상호 연계" .-> C1
```

## 3. 커리큘럼 구성 (6개 챕터)

| 단계 | 단원 | 폴더 | 핵심 주제 | 주요 입력 자산 (`data/`) | 산출물 (`data/outputs/`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **입문 기초** | `ch00` | [ch00_foundation_mat_drawing_and_stream](./chapters/ch00_foundation_mat_drawing_and_stream/README.md) | `Mat`/채널, ROI, 보간법, 도형/텍스트, Bitwise 로고 합성, 비디오 스트림 | `images/lena.png`, `images/opencv_logo.png`, `videos/roadway_01.mp4` | `ch00_opencv_mat_bitwise_grid.png` |
| **입문 기초** | `ch01` | [ch01_foundation_contour_cascade_and_hsv_tracking](./chapters/ch01_foundation_contour_cascade_and_hsv_tracking/README.md) | Contour 도형 분류, 도로 차선 ROI+HoughP, Haar Cascade 얼굴 검출, HSV/CamShift 단일 추적 | `images/shapes.png`, `images/faces.jpg`, `haar_cascades/*.xml`, `sequences/conveyor_mot_frames.npz` | `ch01_detection_and_camshift_grid.png` |
| **Stage A (고전)** | `ch02` | [ch02_classic_motion_kalman_sort](./chapters/ch02_classic_motion_kalman_sort/README.md) | 모션 검출 & 클래식 SORT (배경 차분, LK 광학 흐름, Kalman, Hungarian IoU) | `sequences/conveyor_mot_frames.npz`, `sequences/mot_detections_and_gt.json` | `ch01_sort_report.json` |
| **Stage A (고전)** | `ch03` | [ch03_classic_appearance_roi_mota](./chapters/ch03_classic_appearance_roi_mota/README.md) | 외관 매칭(Color Hist+HOG), 마할라노비스, Two-Stream, 멀티스레드 큐, MOTA | `sequences/conveyor_mot_frames.npz`, `sequences/mot_detections_and_gt.json` | `ch02_tracks_roi.png` |
| **Stage B (최신)** | `ch04` | [ch04_modern_bytetrack_botsort](./chapters/ch04_modern_bytetrack_botsort/README.md) | ByteTrack(2단계), BoT-SORT(Affine CMC + Re-ID), OC-SORT 비교 | `sequences/mot_detections_and_gt.json` | `ch03_mot_comparison.json` |
| **Stage B (최신)** | `ch05` | [ch05_modern_pose_hota_async_pipeline](./chapters/ch05_modern_pose_hota_async_pipeline/README.md) | 17관절 낙상/침입 감지, 시공간 어텐션, IDF1/HOTA, Cross-Cam Re-ID, asyncio 큐 | `poses/worker_keypoints_seq.json` | `ch04_tracking_events.jsonl` |

## 4. `learn_computervision` ↔ `learn_opencv` 상호 연계 학습 맵

| 주제 | `learn_opencv` (Part 2-4: OpenCV 응용·트래킹) | `learn_computervision` (Part 2-1: 영상 물리·전처리) |
| :--- | :--- | :--- |
| 기초 영상 표현 | `ch00` (`Mat`, BGR↔RGB, ROI, Bitwise, `VideoCapture`) | `ch00` ($I=L\times R$, 표본화/양자화, 2D 합성곱) |
| 에지·직선·도형 | `ch01` (Contour 분류, 도로 차선 `HoughLinesP`) | `ch02` (Canny NMS, Hesse `(ρ,θ)` Hough 직선, `lines.png`) |
| 색공간·임계처리 | `ch01` (HSV `inRange` + MeanShift/CamShift 추적) | `ch01` (RGB/HSV/LAB, CLAHE, Otsu/Adaptive) |

## 5. 설치 및 실행 가이드

### 의존성 설치 (`requirements.txt`)
```bash
pip install -r requirements.txt
# 또는 uv 사용 시
uv pip install -r requirements.txt
```

### 직접 스크립트 실행 & 자동 테스트 (`PYTHONPATH` 불필요)
```bash
python -m shared.lecture_data
python chapters/ch00_foundation_mat_drawing_and_stream/01_beginner.py
python chapters/ch01_foundation_contour_cascade_and_hsv_tracking/02_expert.py
pytest chapters -v
```

### 기능별 세분화 실습 스크립트 (`step01_*.py` ~ `step04_*.py`)
모든 챕터(`ch00`~`ch05`)는 기존의 `01_beginner.py`, `02_expert.py`, `lab_minimal.ipynb` 구성을 그대로 유지하면서, 핵심 개념을 기능 단위로 분리해 즉시 단독 실행할 수 있는 **4개의 독립 실습 스크립트(`step01_*.py` ~ `step04_*.py`)** 와 한국어 학습 주석을 함께 제공합니다.

```bash
# 예시: 특정 단원의 개별 기능만 단독 실행
python chapters/ch03_classic_appearance_roi_mota/step01_color_hist_and_hog_reid.py
python chapters/ch04_modern_bytetrack_botsort/step01_bytetrack_two_stage_assoc.py
python chapters/ch05_modern_pose_hota_async_pipeline/step03_hota_idf1_and_crosscam_reid.py
```

### 파트 공통 Docker 컨테이너 실행 (`part2_dl_app`)
상세 가이드는 [`dockers/README.md`](./dockers/README.md)를 참고하세요.
```bash
cd dockers
./run.sh clone learn_opencv
./run.sh test learn_opencv
```

> 기존 `basic/`, `processing/`, `detection/` 원본과 주제 외 폴더(`machine_learning/`, `with_IOT/` 등)는 [`etc/README.md`](./etc/README.md)에 정리되어 있습니다.

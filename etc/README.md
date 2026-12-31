# `etc/` — 레거시 스크립트 및 주제 외 자료 아카이브 (`learn_opencv`)

권장 저장소 구조(`chapters/`, `data/`, `shared/`, `dockers/`, `.vscode/`, `etc/`)를 유지하기 위해, 기존 저장소의 원본 실습 스크립트와 핵심 주제(OpenCV 객체인식·트래킹) 외 자료를 이곳에 정리합니다.

## 1. `etc/legacy_scripts/` → 신규 커리큘럼 통합 매핑

| 보관 경로 (`etc/legacy_scripts/`) | 주요 내용 | 통합·연계된 챕터 |
| :--- | :--- | :--- |
| `basic/` | `Mat`/픽셀 접근, ROI 크롭·리사이즈, 도형·텍스트 그리기, Bitwise 합성(`07.bitwise_op.py`, `08.bitwise_overlap.py`), 비디오 읽기 | [`ch00_foundation_mat_drawing_and_stream`](../chapters/ch00_foundation_mat_drawing_and_stream/README.md) |
| `processing/` | 채널 분리·병합, 보간법, 스트림 속성(`11 Obtaining frame stream properties.ipynb`), HSV 색상 추적 범위(`findHSVToTrack.py`) | [`ch00`](../chapters/ch00_foundation_mat_drawing_and_stream/README.md), [`ch01`](../chapters/ch01_foundation_contour_cascade_and_hsv_tracking/README.md) |
| `detection/` | Contour 도형 분류(`DetectShapesOfObjectsWithContour_*`), 차선 검출(`DetectRoadLane_01.py`), Haar Cascade 얼굴 검출(`DetectFaceswithCascadeClassifier.py`), HSV/CamShift(`camshift.py`, `ObjectTracking_inRange.py`) | [`ch01_foundation_contour_cascade_and_hsv_tracking`](../chapters/ch01_foundation_contour_cascade_and_hsv_tracking/README.md) |
| `detection/` (모션/광학 흐름) | 배경 차분(`Tracking_Backgroundsubtraction.py`), 프레임 차분(`frame_diff.py`), 광학 흐름(`optical_flow.py`) | [`ch02_classic_motion_kalman_sort`](../chapters/ch02_classic_motion_kalman_sort/README.md) |

## 2. 기타 주제 외 보관 자료 (`etc/`)

| 경로 | 사유 |
| :--- | :--- |
| `etc/machine_learning/` | Pygame `AI_snake` 강화학습 게임, 구버전 TensorFlow 1/2 `DNN` 예제 (비전 트래킹 핵심 외) |
| `etc/with_IOT/` | 라즈베리파이 `picamera`, SMTP 메일 발송, `pyaudio`, Flask mjpg 스트리머 |
| `etc/networks/` | UDP/ROS 카메라 소켓 실험 코드 |
| `etc/ownhaar/` | ImageNet 긍정/부정 이미지 크롤링 스크립트 |
| `etc/legacy_datasets/` | `handMNIST2828_predict.xlsx`, `mnist_own_5.png`, `dataset/{cats,dogs}`, 과거 생성 비디오(`output.mp4`, `output.avi`) |
| `etc/scratch/` | 루트에 있던 일회성 테스트 파일(`dst.jpg`, `test.py`) |

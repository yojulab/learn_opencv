# `learn_opencv` 실습 데이터셋 안내 (`data/`)

기존 `datas/`의 OpenCV 실습 자산을 표준 경로(`data/images/`, `data/videos/`, `data/haar_cascades/`)로 통합하고, 주제 외 ML/테스트 데이터는 `etc/legacy_datasets/`로 이관했습니다.

| 경로 | 형식 | 설명 | 사용 챕터 |
| :--- | :--- | :--- | :--- |
| `data/images/` (33장) | PNG / JPG | `lena.png`, `opencv_logo.png`, `shapes.png`, `faces.jpg`, `sudoku.jpg`, `people.jpg`, `licenseplate_01..03.jpg`, `namecard_*`, `qr_*` 등 | `ch00`, `ch01` |
| `data/videos/` (8개) | MP4 | `roadway_01..03.mp4`, `solidWhiteRight.mp4`, `licenseplate_01..02.mp4`, `Armbot.mp4`, `qr.mp4` | `ch00`, `ch01` |
| `data/haar_cascades/` (4개) | XML | `haarcascade_frontalface_default.xml`, `haarcascade_eye.xml`, `haarcascade_mcs_nose.xml`, `haarcascade_russian_plate_number.xml` | `ch01` |
| `data/sequences/conveyor_mot_frames.npz` | NumPy NPZ | 30프레임(`96x96x3`) RGB 다중 객체 시퀀스, 배경 템플릿(`bg_gray`), 카메라 지터(`jitter_xy`), 아핀 보정 행렬(`affine_cmc`) | `ch01`, `ch02`, `ch03`, `ch04` |
| `data/sequences/mot_detections_and_gt.json` | JSON | 고/저신뢰도 검출 박스(가려짐·미검출·FP 포함), GT 트랙, 가상선(`virtual_line`), 다각형 ROI(`roi_polygon`) | `ch02`, `ch03`, `ch04` |
| `data/poses/worker_keypoints_seq.json` | JSON | 작업자 17개 관절(`walk` → `intrusion` → `fall`) 24프레임 시퀀스, HOTA/IDF1 로그, Cam-A/Cam-B Re-ID 타임스탬프 로그 | `ch05` |
| `data/outputs/` | (`.gitignore`) | 실행 중 생성되는 리포트 JSON/JSONL 및 시각화 PNG 산출물 | `ch00`~`ch05` |

## 재생성 명령 (합성 시퀀스/포즈 자산)

```bash
python -m shared.lecture_data
```

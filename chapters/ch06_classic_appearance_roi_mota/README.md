# Ch02. 외관 매칭(Hist+HOG), Two-Stream 분류, 멀티스레드 큐, ROI & MOTA

- **입력 자산**: `data/sequences/conveyor_mot_frames.npz`, `data/sequences/mot_detections_and_gt.json`
- **핵심 구현**: RGB 컬러 히스토그램(Bhattacharyya) + HOG 디스크립터, 마할라노비스 게이팅, Two-Stream(공간+모션) 클래식 행동 분류기, `threading` + `queue.Queue` 프레임 처리 큐, CCW 가상선 교차 및 Ray-Casting ROI 침입 감지, MOTA/MOTP/IDSW/FM 평가
- **산출물**: `data/outputs/ch02_tracks_roi.png`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch06_classic_appearance_roi_mota/01_beginner.py
python chapters/ch06_classic_appearance_roi_mota/02_expert.py
pytest chapters/ch06_classic_appearance_roi_mota -v
```

## 기능별 독립 실습 스크립트 (`step01`~`step04`)

| 단계 | 파일 | 핵심 기능 | 직접 실행 명령 |
| :---: | :--- | :--- | :--- |
| `step01` | `step01_color_hist_and_hog_reid.py` | 정규화 RGB 컬러 히스토그램 + HOG Re-ID 코사인 유사도 비교 | `python chapters/ch06_classic_appearance_roi_mota/step01_color_hist_and_hog_reid.py` |
| `step02` | `step02_mahalanobis_and_twostream.py` | 제곱 마할라노비스 카이제곱 게이팅 & Two-Stream 고전 행동 분류 | `python chapters/ch06_classic_appearance_roi_mota/step02_mahalanobis_and_twostream.py` |
| `step03` | `step03_ccw_line_and_polygon_roi.py` | CCW 선분 교차 가상선 카운팅 & Ray-Casting 다각형 ROI 침입 감지 | `python chapters/ch06_classic_appearance_roi_mota/step03_ccw_line_and_polygon_roi.py` |
| `step04` | `step04_multithread_queue_and_mota.py` | `threading`+`queue.Queue` 파이프라인 & CLEAR MOT(MOTA/MOTP/IDSW/FM) 평가 | `python chapters/ch06_classic_appearance_roi_mota/step04_multithread_queue_and_mota.py` |

# Ch02. 외관 매칭(Hist+HOG), Two-Stream 분류, 멀티스레드 큐, ROI & MOTA

- **입력 자산**: `data/sequences/conveyor_mot_frames.npz`, `data/sequences/mot_detections_and_gt.json`
- **핵심 구현**: RGB 컬러 히스토그램(Bhattacharyya) + HOG 디스크립터, 마할라노비스 게이팅, Two-Stream(공간+모션) 클래식 행동 분류기, `threading` + `queue.Queue` 프레임 처리 큐, CCW 가상선 교차 및 Ray-Casting ROI 침입 감지, MOTA/MOTP/IDSW/FM 평가
- **산출물**: `data/outputs/ch02_tracks_roi.png`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch03_classic_appearance_roi_mota/01_beginner.py
python chapters/ch03_classic_appearance_roi_mota/02_expert.py
pytest chapters/ch03_classic_appearance_roi_mota -v
```

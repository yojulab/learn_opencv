# Ch01. 모션 검출, 광학 흐름 & 클래식 SORT

- **입력 자산**: `data/sequences/conveyor_mot_frames.npz`, `data/sequences/mot_detections_and_gt.json`
- **핵심 구현**: 적응형 가우시안 배경 차분(선택적 배경 업데이트), Lucas-Kanade 광학 흐름, 6차원 등속 칼만 필터 + Hungarian IoU SORT (`cv2` 미설치 시 NumPy/SciPy 폴백)
- **산출물**: `data/outputs/ch01_sort_report.json`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch02_classic_motion_kalman_sort/01_beginner.py
python chapters/ch02_classic_motion_kalman_sort/02_expert.py
pytest chapters/ch02_classic_motion_kalman_sort -v
```

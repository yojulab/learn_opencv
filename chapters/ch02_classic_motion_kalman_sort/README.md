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

## 기능별 독립 실행 스크립트 (`step01` ~ `step04`)

| 파일 | 핵심 기능 | 직접 실행 명령 |
| :--- | :--- | :--- |
| `step01_adaptive_bg_subtraction.py` | 전경 제외 선택적 EMA(`(1-α)B + αI`) 적응형 배경 차분 및 GT 재현율 평가 | `python chapters/ch02_classic_motion_kalman_sort/step01_adaptive_bg_subtraction.py` |
| `step02_lucas_kanade_optical_flow.py` | 공간·시간 미분(`Ix, Iy, It`) 최소자승 정규방정식 기반 Lucas-Kanade 광학 흐름 | `python chapters/ch02_classic_motion_kalman_sort/step02_lucas_kanade_optical_flow.py` |
| `step03_kalman_filter_motion_model.py` | 6차원 등속 칼만 필터 `predict`/`update` 및 검출 누락(`t=14`) 관성 예측 검증 | `python chapters/ch02_classic_motion_kalman_sort/step03_kalman_filter_motion_model.py` |
| `step04_hungarian_iou_sort.py` | `1 - IoU` 비용 행렬, 헝가리안 알고리즘 매칭 및 SORT 트랙 생명주기 관리 | `python chapters/ch02_classic_motion_kalman_sort/step04_hungarian_iou_sort.py` |

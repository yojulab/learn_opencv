# Ch03. SORT vs ByteTrack vs BoT-SORT vs OC-SORT 비교

- **입력 자산**: `data/sequences/mot_detections_and_gt.json` (가려짐 저신뢰도 검출 및 카메라 지터/패닝 포함)
- **핵심 구현**: 동일 시퀀스 대상 SORT, ByteTrack(2단계 연관), BoT-SORT(Affine CMC + L2 Re-ID 코사인 융합), OC-SORT(관측 중심 속도 방향 일관성 비용) 정량 비교
- **산출물**: `data/outputs/ch03_mot_comparison.json`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch07_modern_bytetrack_botsort/01_beginner.py
python chapters/ch07_modern_bytetrack_botsort/02_expert.py
pytest chapters/ch07_modern_bytetrack_botsort -v
```

## 기능별 독립 실습 스크립트 (`step01`~`step04`)

| 단계 | 파일 | 핵심 기능 | 직접 실행 명령 |
| :---: | :--- | :--- | :--- |
| `step01` | `step01_bytetrack_two_stage_assoc.py` | ByteTrack 2단계 연관(고신뢰도 1차 + 저신뢰도 2차) 가려짐 복구 | `python chapters/ch07_modern_bytetrack_botsort/step01_bytetrack_two_stage_assoc.py` |
| `step02` | `step02_affine_camera_motion_comp.py` | 2×3 아핀 행렬(`affine_2x3`) 기반 카메라 급패닝(CMC) 전후 IoU 비교 | `python chapters/ch07_modern_bytetrack_botsort/step02_affine_camera_motion_comp.py` |
| `step03` | `step03_botsort_iou_reid_fusion.py` | BoT-SORT 기하 IoU 비용 + L2 Re-ID 코사인 외관 비용 게이팅·융합 | `python chapters/ch07_modern_bytetrack_botsort/step03_botsort_iou_reid_fusion.py` |
| `step04` | `step04_ocsort_velocity_benchmark.py` | OC-SORT 속도 방향 일관성 비용 & 4종 트래커(SORT/Byte/BoT/OC) 벤치마크 | `python chapters/ch07_modern_bytetrack_botsort/step04_ocsort_velocity_benchmark.py` |

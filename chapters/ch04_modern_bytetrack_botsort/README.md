# Ch03. SORT vs ByteTrack vs BoT-SORT vs OC-SORT 비교

- **입력 자산**: `data/sequences/mot_detections_and_gt.json` (가려짐 저신뢰도 검출 및 카메라 지터/패닝 포함)
- **핵심 구현**: 동일 시퀀스 대상 SORT, ByteTrack(2단계 연관), BoT-SORT(Affine CMC + L2 Re-ID 코사인 융합), OC-SORT(관측 중심 속도 방향 일관성 비용) 정량 비교
- **산출물**: `data/outputs/ch03_mot_comparison.json`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch04_modern_bytetrack_botsort/01_beginner.py
python chapters/ch04_modern_bytetrack_botsort/02_expert.py
pytest chapters/ch04_modern_bytetrack_botsort -v
```

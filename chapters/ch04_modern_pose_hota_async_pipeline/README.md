# Ch04. 포즈 행동인식, 시공간 어텐션, HOTA/IDF1 & 비동기 파이프라인

- **입력 자산**: `data/poses/worker_keypoints_seq.json` (17관절 `walk` → `intrusion` → `fall` 시퀀스 및 Cam-A/Cam-B Re-ID 로그)
- **핵심 구현**: 관절 기하학/종횡비/기울기 기반 낙상·침입 감지, 시공간 어텐션 가중치 요약, IDF1/HOTA 평가기, Cross-Camera 타임스탬프 Re-ID 매칭, `asyncio.Queue` 비동기 이벤트 파이프라인
- **산출물**: `data/outputs/ch04_tracking_events.jsonl`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch04_modern_pose_hota_async_pipeline/01_beginner.py
python chapters/ch04_modern_pose_hota_async_pipeline/02_expert.py
pytest chapters/ch04_modern_pose_hota_async_pipeline -v
```

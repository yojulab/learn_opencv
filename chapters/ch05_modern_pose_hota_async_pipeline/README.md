# Ch04. 포즈 행동인식, 시공간 어텐션, HOTA/IDF1 & 비동기 파이프라인

- **입력 자산**: `data/poses/worker_keypoints_seq.json` (17관절 `walk` → `intrusion` → `fall` 시퀀스 및 Cam-A/Cam-B Re-ID 로그)
- **핵심 구현**: 관절 기하학/종횡비/기울기 기반 낙상·침입 감지, 시공간 어텐션 가중치 요약, IDF1/HOTA 평가기, Cross-Camera 타임스탬프 Re-ID 매칭, `asyncio.Queue` 비동기 이벤트 파이프라인
- **산출물**: `data/outputs/ch04_tracking_events.jsonl`

## 4가지 실행 모드

```bash
python -m shared.lecture_data
python chapters/ch05_modern_pose_hota_async_pipeline/01_beginner.py
python chapters/ch05_modern_pose_hota_async_pipeline/02_expert.py
pytest chapters/ch05_modern_pose_hota_async_pipeline -v
```

## 기능별 독립 실습 스크립트 (`step01`~`step04`)

| 단계 | 파일 | 핵심 기능 | 직접 실행 명령 |
| :---: | :--- | :--- | :--- |
| `step01` | `step01_pose_keypoints_fall_rule.py` | COCO 17관절 내각·종횡비·기울기·하강속도 기반 `walk`·`intrusion`·`fall` 판정 | `python chapters/ch05_modern_pose_hota_async_pipeline/step01_pose_keypoints_fall_rule.py` |
| `step02` | `step02_spatiotemporal_attention.py` | 소프트맥스 시공간 어텐션 가중치 기반 낙상 핵심 프레임 자동 요약 | `python chapters/ch05_modern_pose_hota_async_pipeline/step02_spatiotemporal_attention.py` |
| `step03` | `step03_hota_idf1_and_crosscam_reid.py` | `DetA`·`AssA` 기하평균 HOTA / IDF1 산출 & Cross-Camera Re-ID 매칭 | `python chapters/ch05_modern_pose_hota_async_pipeline/step03_hota_idf1_and_crosscam_reid.py` |
| `step04` | `step04_async_event_jsonl_logger.py` | `asyncio.Queue` 비동기 이벤트 처리 & JSONL 직렬화 스키마 검증 | `python chapters/ch05_modern_pose_hota_async_pipeline/step04_async_event_jsonl_logger.py` |

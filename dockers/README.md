# Docker 실습 환경 가이드 (`learn_opencv`)

## 4가지 실행 모드

1. **데이터셋 재생성**: `python -m shared.lecture_data` (`data/sequences/`, `data/poses/`)
2. **직접 스크립트 실행** (`PYTHONPATH` 불필요): `python chapters/ch01_classic_motion_kalman_sort/02_expert.py`
3. **로컬 pytest 검증**: `pytest chapters -v`
4. **Docker 컨테이너 실행**:

```bash
cd dockers
./run.sh --profile app up -d --build
./run.sh exec app pytest chapters -v
```

## 단원별 스크립트 실행 예시

```bash
./run.sh exec app python chapters/ch01_classic_motion_kalman_sort/01_beginner.py
./run.sh exec app python chapters/ch01_classic_motion_kalman_sort/02_expert.py
./run.sh exec app python chapters/ch02_classic_appearance_roi_mota/02_expert.py
./run.sh exec app python chapters/ch03_modern_bytetrack_botsort/02_expert.py
./run.sh exec app python chapters/ch04_modern_pose_hota_async_pipeline/02_expert.py
```

## 문제 해결 (Troubleshooting)

- **권한 오류 (`run.sh`)**: `chmod +x dockers/run.sh` 실행
- **산출물 확인**: 실행 결과 JSON/JSONL/PNG는 `data/outputs/`(Git 추적 제외)에 저장됩니다.
- **중지 및 정리**: `./run.sh --profile app down`

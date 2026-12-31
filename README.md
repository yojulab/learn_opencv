# learn_opencv — Part 2-4. 객체인식 & 트래킹

클래식 모션 검출·칼만 필터 기반 SORT에서 출발해 외관 매칭(Color Hist + HOG)·Two-Stream 행동 분류·멀티스레드 큐·ROI/MOTA 평가, 현대적 ByteTrack/BoT-SORT/OC-SORT 비교, 포즈 기반 낙상/침입 인식·시공간 어텐션·HOTA 평가·비동기 멀티카메라 JSONL 파이프라인까지 **오프라인 실데이터 자산(`data/`) 기반**으로 재현 가능하도록 구성한 실습 저장소입니다.

## 커리큘럼 매핑 요약

| 단원 | 폴더 | 핵심 주제 | 알고리즘/지표 | 입력 자산 (`data/`) | 산출물 (`data/outputs/`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Ch 01 | `chapters/ch01_classic_motion_kalman_sort` | 모션 검출 & 클래식 SORT | 적응형 가우시안 배경 차분, Lucas-Kanade 광학 흐름, Kalman Filter, Hungarian IoU | `sequences/conveyor_mot_frames.npz`, `sequences/mot_detections_and_gt.json` | `ch01_sort_report.json` |
| Ch 02 | `chapters/ch02_classic_appearance_roi_mota` | 외관 매칭, ROI & MOTA | 컬러 히스토그램 + HOG, 마할라노비스 게이팅, Two-Stream 분류, 멀티스레드 큐, CCW 라인/ROI, MOTA/MOTP/IDSW | `sequences/conveyor_mot_frames.npz`, `sequences/mot_detections_and_gt.json` | `ch02_tracks_roi.png` |
| Ch 03 | `chapters/ch03_modern_bytetrack_botsort` | ByteTrack, BoT-SORT & OC-SORT | SORT vs 2단계 연관 vs Affine CMC + Re-ID 융합 vs 속도 방향 일관성 비교 | `sequences/mot_detections_and_gt.json` | `ch03_mot_comparison.json` |
| Ch 04 | `chapters/ch04_modern_pose_hota_async_pipeline` | 포즈 행동인식 & HOTA 비동기 | 17관절 낙상/침입 감지, 시공간 어텐션, IDF1/HOTA, Cross-Camera Re-ID, asyncio 큐 | `poses/worker_keypoints_seq.json` | `ch04_tracking_events.jsonl` |

## 4가지 실행 모드 (4 Execution Modes)

1. **데이터셋 생성(선택, 기본 커밋 자산 포함)**
   ```bash
   python -m shared.lecture_data
   ```
2. **직접 스크립트 실행 (`PYTHONPATH` 불필요)**
   ```bash
   python chapters/ch01_classic_motion_kalman_sort/01_beginner.py
   python chapters/ch01_classic_motion_kalman_sort/02_expert.py
   ```
3. **자동 검증 테스트 (`pytest`)**
   ```bash
   pytest chapters -v
   ```
4. **Docker 컨테이너 실행**
   ```bash
   cd dockers && ./run.sh --profile app up -d --build
   ./run.sh exec app pytest chapters -v
   ```

## 전체 파이프라인 아키텍처

```mermaid
flowchart LR
    A["Ch01: Motion & SORT\n(BG Sub / LK / Kalman)"] --> B["Ch02: Appearance & ROI\n(Hist+HOG / Thread / MOTA)"]
    B --> C["Ch03: Modern MOT\n(ByteTrack / BoT-SORT / OC-SORT)"]
    C --> D["Ch04: Pose, HOTA & Async\n(Action / Cross-Cam / JSONL)"]
```

## 실습 파일 가이드 (`01_beginner.py` vs `02_expert.py` vs `lab_minimal.ipynb`)

- **`01_beginner.py`**: 핵심 원리를 최소 코드로 확인하는 입문 스크립트 (`run_beginner() -> dict`)
- **`02_expert.py`**: Pydantic/dataclass 검증, 정량 평가 지표, 산출물(`data/outputs/`) 저장을 포함한 실무형 코드 (`run_expert() -> dict`)
- **`lab_minimal.ipynb`**: Markdown 설명과 입문·전문가 실행 비교 셀로 구성된 경량 노트북
- **`test_chXX.py`**: 오프라인에서 핵심 수치 불변식 및 산출물 생성을 자동 검증하는 pytest 테스트

<!-- PART-DOCKER-GUIDE:START -->
> **파트 공통 Docker 안내 (`part2_dl_app`)**: 상세 가이드는 [`dockers/README.md`](./dockers/README.md)를 참고하세요.

```bash
# PART2 공통 컨테이너 (part2_dl_app)가 이미 실행 중이면 재빌드 없이 clone으로 추가
cd learn_computervision/dockers   # 또는 현재 저장소 dockers/
./run.sh clone learn_opencv
./run.sh test learn_opencv
```
<!-- PART-DOCKER-GUIDE:END -->

---

## Legacy / Reference Archive

# learn_opencv
opencv2 with python3 for lecture with eclipse
#### 기본
[파이썬 코딩 무료 강의 (활용편6) - OpenCV 이미지 처리, 얼굴 인식을 통한 캐릭터 씌우기를 해보아요](https://youtu.be/XK3eU9egll8)

#### prime link
OpenCV Python 강좌 - 9. 두가지 색 검출하기 - YouTube.  
[따라學IT] 01. 사용자 관리 - 사용자 관련 파일 이론 - YouTube.  
mok 개발일지 | ROS tf란? tf 라이브러리 사용하기.  
Turtlebot Line Follower — Gaitech EDU 2.5 documentation.  
Lecture 1 | Foundations of Deep Learning (1/3) - YouTube.  

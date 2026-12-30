# learn_opencv — Part 2-4. 객체인식 & 트래킹

클래식 모션 검출·칼만 필터 기반 SORT에서 출발해 외관 매칭·ROI 카운팅·MOTA 평가, 현대적 ByteTrack/BoT-SORT, 포즈 기반 행동 인식·HOTA 평가·비동기 멀티카메라 파이프라인까지 **오프라인 환경에서 재현 가능하도록** 구성한 실습 저장소입니다.

## 커리큘럼 매핑 요약

| 단원 | 폴더 | 핵심 주제 | 알고리즘/지표 |
| :--- | :--- | :--- | :--- |
| Ch 01 | `chapters/ch01_classic_motion_kalman_sort` | 모션 검출 & 클래식 SORT | 적응형 가우시안 배경 차분, Lucas-Kanade 광학 흐름, Kalman Filter, Hungarian IoU |
| Ch 02 | `chapters/ch02_classic_appearance_roi_mota` | 외관 매칭, ROI & MOTA | 컬러 히스토그램 + 마할라노비스 게이팅, CCW 교차 라인 카운팅, Ray-Casting ROI, MOTA/MOTP/IDSW |
| Ch 03 | `chapters/ch03_modern_bytetrack_botsort` | ByteTrack & BoT-SORT | 2단계(고/저신뢰도) 연관, Affine CMC, L2 정규화 Re-ID 코사인 융합 |
| Ch 04 | `chapters/ch04_modern_pose_hota_async_pipeline` | 포즈 행동인식 & HOTA 비동기 | 관절 각도/속도 낙상 감지, IDF1/HOTA, Cross-Camera Re-ID, 비동기 프레임 큐 & JSON 로거 |

## 전체 파이프라인 아키텍처

```mermaid
flowchart LR
    A["Ch01: Motion & SORT\n(BG Sub / LK / Kalman)"] --> B["Ch02: Appearance & ROI\n(Histogram / CCW / MOTA)"]
    B --> C["Ch03: ByteTrack & BoT-SORT\n(2-Stage / CMC / Re-ID)"]
    C --> D["Ch04: Pose, HOTA & Async\n(Action / Cross-Cam / Queue)"]
```

## Docker 3단계 빠른 시작

```bash
cd dockers
./run.sh --profile app up -d --build
./run.sh exec app pytest -v
```

## 실습 파일 가이드 (`01_beginner.py` vs `02_expert.py` vs `lab_minimal.ipynb`)

- **`01_beginner.py`**: 핵심 원리를 최소 코드(40~70줄)로 확인하는 입문 스크립트 (`run_beginner() -> dict`)
- **`02_expert.py`**: Pydantic/dataclass 검증, 정량 평가 지표, 예외/폴백 처리를 포함한 실무형 코드 (`run_expert() -> dict`)
- **`lab_minimal.ipynb`**: Markdown 설명과 입문·전문가 실행 비교 셀로 구성된 경량 노트북
- **`test_chXX.py`**: 오프라인에서 핵심 수치 불변식을 자동 검증하는 pytest 테스트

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

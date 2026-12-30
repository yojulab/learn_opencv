# Ch01. 모션 검출, 광학 흐름 & 클래식 SORT 트래커

## 1. 단원 학습 목표 & 아키텍처 위치

이 단원은 객체인식 & 트래킹 파이프라인의 출발점으로, 외부 딥러닝 가중치 없이도 영상 프레임의 전경 모션을 분리하고 다중 객체의 ID를 시간축에서 유지하는 고전 알고리즘을 익힙니다.

- 적응형 가우시안 이동 평균(Running Average) 기반 배경 차분(Background Subtraction)으로 움직이는 전경 마스크를 추출합니다.
- 공간·시간 그래디언트 기반 Lucas-Kanade 광학 흐름(Optical Flow)으로 패치 변위 벡터 `(dx, dy)`를 추정합니다.
- 등속(Constant-Velocity) 선형 칼만 필터(Kalman Filter)와 `scipy.optimize.linear_sum_assignment`(Hungarian Algorithm) 기반 IoU 매칭으로 클래식 SORT 트래커를 구현합니다.

## 2. 아키텍처 / 파이프라인 다이어그램 (Mermaid)

```mermaid
flowchart LR
    F["합성 프레임 시퀀스\n(H x W)"] --> BG["적응형 배경 차분\n(Running Gaussian)"]
    F --> LK["Lucas-Kanade\n(광학 흐름 변위)"]
    BG --> DET["바운딩 박스 검출\n(Foreground Centroid)"]
    DET --> KF["칼만 필터 예측\n(등속 상태 x,y,vx,vy)"]
    KF --> HUNG["Hungarian IoU 매칭\n(linear_sum_assignment)"]
    HUNG --> TRK["SORT 트랙 ID 유지\n(Birth / Update / Death)"]
```

## 3. 디렉터리 및 소스 파일 구조

| 파일 | 역할 |
| :--- | :--- |
| `__init__.py` | 단원 패키지 초기화 |
| `01_beginner.py` | 배경 차분 + 단순 등속 예측 + IoU 매칭 최소 실습 |
| `02_expert.py` | Pydantic 검증, Lucas-Kanade 광학 흐름, 칼만 필터 + Hungarian SORT 및 정량 지표 |
| `lab_minimal.ipynb` | 입문/전문가 실행 결과 비교용 경량 Jupyter 노트북 |
| `test_ch01.py` | 수치 불변식 및 반환 스키마 검증용 pytest |

## 4. 실습 방식 & 실행 명령어

### Docker 실행
```bash
cd dockers
./run.sh exec app python chapters/ch01_classic_motion_kalman_sort/01_beginner.py
./run.sh exec app python chapters/ch01_classic_motion_kalman_sort/02_expert.py
./run.sh exec app pytest chapters/ch01_classic_motion_kalman_sort/test_ch01.py -v
```

### 로컬 실행
```bash
PYTHONPATH=. python chapters/ch01_classic_motion_kalman_sort/01_beginner.py
PYTHONPATH=. python chapters/ch01_classic_motion_kalman_sort/02_expert.py
PYTHONPATH=. pytest chapters/ch01_classic_motion_kalman_sort/test_ch01.py -v
```

### AI CLI 실습 프롬프트 (3선)
1. "적응형 가우시안 배경 모델의 학습률 `alpha`가 0.02일 때와 0.2일 때 잔상(Ghosting)과 전경 검출률의 트레이드오프를 설명해줘."
2. "Lucas-Kanade 행렬 `A^T A`의 고유값이 작아지는 Aperture Problem을 완화하기 위한 정규화 방법을 코드로 제안해줘."
3. "SORT에서 `max_age`와 `min_hits` 하이퍼파라미터가 ID Switch와 False Positive 트랙 수에 미치는 영향을 분석해줘."

## 5. 핵심 체크리스트 & 실무 팁

- [ ] 배경 모델 초기화 시 첫 프레임을 그대로 복사해 초기 전경 오탐을 방지했는가?
- [ ] Lucas-Kanade 최소제곱 해 계산 시 `A^T A`가 특이(Singular) 행렬일 때 예외/폴백을 처리했는가?
- [ ] Hungarian 비용 행렬에서 IoU 임계값 미만 매칭을 반드시 후처리 필터링했는가?
- [ ] 실무 팁: SORT는 외관 정보를 사용하지 않으므로 장시간 가려짐(Occlusion)이 잦은 환경에서는 Ch02의 외관 특징이나 Ch03의 ByteTrack/BoT-SORT로 확장하세요.

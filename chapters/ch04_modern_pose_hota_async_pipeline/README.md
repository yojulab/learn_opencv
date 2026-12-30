# Ch04. 포즈 행동인식, HOTA 평가 & 비동기 멀티카메라 파이프라인

## 1. 단원 학습 목표 & 아키텍처 위치

`learn_opencv`의 마지막 단원으로, 트래킹 결과 위에서 고수준 행동 인식(낙상/서 있음)을 수행하고, 현대 표준 지표인 `IDF1`/`HOTA`와 멀티카메라 Cross-Camera Re-ID, 비동기(`asyncio`) 프레임 샘플링 파이프라인을 완성합니다.

- 관절 키포인트(어깨-엉덩이-무릎)의 각도, 수직 하강 속도, 바운딩 박스 종횡비(`w/h`)로 낙상(Fall) 및 서 있음(Standing)을 판별합니다.
- `IDF1` 및 `HOTA = sqrt(DetA * AssA)` 지표를 계산하고, 타임스탬프가 동기화된 다중 카메라의 L2 정규화 임베딩으로 Cross-Camera Re-ID를 수행합니다.
- 프레임 샘플링 비동기 큐(`asyncio.Queue`)로 추론 백프레셔를 제어하고 구조화된 JSON 이벤트 로그를 생성합니다.

## 2. 아키텍처 / 파이프라인 다이어그램 (Mermaid)

```mermaid
flowchart LR
    CAM["멀티카메라 스트림\n(Frame Sampling)"] --> Q["asyncio 추론 큐\n(Backpressure)"]
    Q --> POSE["키포인트 기하학\n(각도/속도/종횡비)"]
    POSE --> REID["Cross-Cam Re-ID\n(Timestamp Sync)"]
    REID --> HOTA["IDF1 / HOTA 평가\n(DetA, AssA)"]
    HOTA --> LOG["JSON 이벤트 로거\n(Fall / Track Alert)"]
```

## 3. 디렉터리 및 소스 파일 구조

| 파일 | 역할 |
| :--- | :--- |
| `__init__.py` | 단원 패키지 초기화 |
| `01_beginner.py` | 관절 각도·종횡비 기반 단순 낙상 감지 실습 |
| `02_expert.py` | IDF1/HOTA 평가기, Cross-Camera Re-ID, asyncio 비동기 프레임 샘플링 큐 및 JSON 이벤트 로거 |
| `lab_minimal.ipynb` | 입문/전문가 실행 결과 비교용 경량 Jupyter 노트북 |
| `test_ch04.py` | 수치 불변식 및 반환 스키마 검증용 pytest |

## 4. 실습 방식 & 실행 명령어

### Docker 실행
```bash
cd dockers
./run.sh exec app python chapters/ch04_modern_pose_hota_async_pipeline/01_beginner.py
./run.sh exec app python chapters/ch04_modern_pose_hota_async_pipeline/02_expert.py
./run.sh exec app pytest chapters/ch04_modern_pose_hota_async_pipeline/test_ch04.py -v
```

### 로컬 실행
```bash
PYTHONPATH=. python chapters/ch04_modern_pose_hota_async_pipeline/01_beginner.py
PYTHONPATH=. python chapters/ch04_modern_pose_hota_async_pipeline/02_expert.py
PYTHONPATH=. pytest chapters/ch04_modern_pose_hota_async_pipeline/test_ch04.py -v
```

### AI CLI 실습 프롬프트 (3선)
1. "MOTA와 비교했을 때 HOTA가 검출 정확도(DetA)와 연관 정확도(AssA)의 균형을 어떻게 잡는지 수식으로 설명해줘."
2. "낙상 감지를 단일 프레임 종횡비만으로 판정할 때 발생하는 오탐(예: 눕기, 숙이기)을 줄이는 시계열 필터링 기법을 제안해줘."
3. "`asyncio.Queue(maxsize=N)`에서 프레임 드랍 정책(Oldest Drop vs Newest Drop)이 실시간 관제 지연시간에 미치는 영향을 비교해줘."

## 5. 핵심 체크리스트 & 실무 팁

- [ ] 관절 각도 계산 시 `arccos` 입력을 `[-1.0, 1.0]`으로 클리핑해 부동소수점 NaN을 방지했는가?
- [ ] Cross-Camera Re-ID에서 타임스탬프 허용 오차(`max_dt_sec`) 밖의 후보를 사전에 제외했는가?
- [ ] 비동기 큐 소비자 종료 시 `queue.join()` 또는 sentinel 처리로 태스크 누수를 방지했는가?
- [ ] 실무 팁: 이벤트 로그는 JSONL 형식으로 기록하고 카메라 ID, 트랙 ID, UTC 타임스탬프를 공통 키로 유지하세요.

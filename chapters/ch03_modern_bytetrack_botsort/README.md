# Ch03. ByteTrack & BoT-SORT 트래킹

## 1. 단원 학습 목표 & 아키텍처 위치

현대 MOT(Multi-Object Tracking)의 대표 기법인 ByteTrack과 BoT-SORT의 핵심 아이디어를 구현하여, 부분 가려짐(Occlusion)과 카메라 흔들림(Camera Motion) 상황에서도 ID를 안정적으로 유지하는 방법을 익힙니다.

- ByteTrack의 **2단계 연관(Two-Stage Association)**: 1단계 고신뢰도(High-conf) 검출 매칭 후, 미매칭 트랙을 저신뢰도(Low-conf) 검출과 2차 매칭해 가려진 ID를 복구합니다.
- BoT-SORT의 **Affine 카메라 모션 보정(CMC)** 으로 예측 박스를 현재 카메라 좌표계로 보정합니다.
- **L2 정규화 Re-ID 임베딩 코사인 거리**와 IoU 비용을 가중 융합하여 외관과 기하학 정보를 동시에 활용합니다.

## 2. 아키텍처 / 파이프라인 다이어그램 (Mermaid)

```mermaid
flowchart LR
    DET["검출 결과\n(High / Low Conf)"] --> CMC["Affine CMC\n(카메라 모션 보정)"]
    CMC --> S1["1단계 매칭\n(High-conf + IoU/Re-ID)"]
    S1 --> S2["2단계 매칭\n(Low-conf로 미매칭 복구)"]
    S2 --> OUT["ID 유지 트랙\n(Recovery Rate 상승)"]
```

## 3. 디렉터리 및 소스 파일 구조

| 파일 | 역할 |
| :--- | :--- |
| `__init__.py` | 단원 패키지 초기화 |
| `01_beginner.py` | ByteTrack 고/저신뢰도 2단계 매칭 최소 실습 |
| `02_expert.py` | Affine CMC + L2 정규화 Re-ID 코사인 융합 BoT-SORT 및 복구율 정량 비교 |
| `lab_minimal.ipynb` | 입문/전문가 실행 결과 비교용 경량 Jupyter 노트북 |
| `test_ch03.py` | 수치 불변식 및 반환 스키마 검증용 pytest |

## 4. 실습 방식 & 실행 명령어

### Docker 실행
```bash
cd dockers
./run.sh exec app python chapters/ch03_modern_bytetrack_botsort/01_beginner.py
./run.sh exec app python chapters/ch03_modern_bytetrack_botsort/02_expert.py
./run.sh exec app pytest chapters/ch03_modern_bytetrack_botsort/test_ch03.py -v
```

### 로컬 실행
```bash
PYTHONPATH=. python chapters/ch03_modern_bytetrack_botsort/01_beginner.py
PYTHONPATH=. python chapters/ch03_modern_bytetrack_botsort/02_expert.py
PYTHONPATH=. pytest chapters/ch03_modern_bytetrack_botsort/test_ch03.py -v
```

### AI CLI 실습 프롬프트 (3선)
1. "ByteTrack이 저신뢰도 박스를 즉시 버리지 않고 2단계 연관에 사용할 때 FP 증가를 억제하는 원리를 설명해줘."
2. "드론/핸드헬드 카메라 환경에서 Affine CMC가 없는 경우와 있는 경우의 IoU 분포 차이를 분석해줘."
3. "BoT-SORT에서 IoU 비용과 Re-ID 코사인 거리를 융합할 때 가중치 `alpha`를 튜닝하는 기준을 제시해줘."

## 5. 핵심 체크리스트 & 실무 팁

- [ ] 저신뢰도 검출 박스로 새 트랙을 생성(Birth)하지 않고 기존 미매칭 트랙 복구에만 사용했는가?
- [ ] Re-ID 임베딩 벡터의 L2 노름이 0인 경우(빈 패치 등)에 대한 분모 0 방지 처리를 했는가?
- [ ] CMC 적용 후 바운딩 박스 좌표가 영상 경계 밖으로 과도하게 이탈하지 않도록 관리했는가?
- [ ] 실무 팁: 엣지 디바이스에서는 모든 프레임에 Re-ID를 실행하기보다 매 N프레임 또는 모호한 매칭(낮은 IoU 마진)에만 선택적으로 활성화하면 FPS를 크게 높일 수 있습니다.

# Ch02. 외관 매칭, ROI 카운팅 & MOTA 평가

## 1. 단원 학습 목표 & 아키텍처 위치

Ch01의 순수 기하학 기반 SORT는 교차(Crossing) 시 ID Switch에 취약합니다. 이 단원에서는 외관 특징과 통계적 거리 게이팅을 추가하고, 현장 관제에 필수적인 가상선 카운팅·ROI 침입 감지·MOTA 품질 평가를 구현합니다.

- RGB/HSV 컬러 히스토그램 특징 벡터와 공분산 역행렬 기반 마할라노비스(Mahalanobis) 거리 게이팅을 결합합니다.
- CCW(Counter-Clockwise) 선분 교차 판정으로 가상 라인 통과 인원을 방향별로 집계하고, Ray-Casting 알고리즘으로 다각형 ROI 침입을 탐지합니다.
- GT와 예측 트랙 로그로부터 `MOTA`, `MOTP`, `ID Switch(IDSW)`, `Fragmentation(FM)`을 산출합니다.

## 2. 아키텍처 / 파이프라인 다이어그램 (Mermaid)

```mermaid
flowchart LR
    T["객체 패치 & 궤적"] --> H["컬러 히스토그램\n(Appearance Feature)"]
    H --> M["마할라노비스 게이팅\n(d^2 <= chi2)"]
    T --> CCW["CCW 가상선 교차\n(Line Counting)"]
    T --> RAY["Ray-Casting 다각형\n(ROI Intrusion)"]
    M --> EVAL["MOTA / MOTP 분석기\n(IDSW / Fragmentation)"]
```

## 3. 디렉터리 및 소스 파일 구조

| 파일 | 역할 |
| :--- | :--- |
| `__init__.py` | 단원 패키지 초기화 |
| `01_beginner.py` | 컬러 히스토그램 유사도 + CCW 가상선 교차 최소 실습 |
| `02_expert.py` | 마할라노비스 게이팅, Ray-Casting ROI 침입 감지 및 MOTA/MOTP/IDSW/FM 분석기 |
| `lab_minimal.ipynb` | 입문/전문가 실행 결과 비교용 경량 Jupyter 노트북 |
| `test_ch02.py` | 수치 불변식 및 반환 스키마 검증용 pytest |

## 4. 실습 방식 & 실행 명령어

### Docker 실행
```bash
cd dockers
./run.sh exec app python chapters/ch02_classic_appearance_roi_mota/01_beginner.py
./run.sh exec app python chapters/ch02_classic_appearance_roi_mota/02_expert.py
./run.sh exec app pytest chapters/ch02_classic_appearance_roi_mota/test_ch02.py -v
```

### 로컬 실행
```bash
PYTHONPATH=. python chapters/ch02_classic_appearance_roi_mota/01_beginner.py
PYTHONPATH=. python chapters/ch02_classic_appearance_roi_mota/02_expert.py
PYTHONPATH=. pytest chapters/ch02_classic_appearance_roi_mota/test_ch02.py -v
```

### AI CLI 실습 프롬프트 (3선)
1. "MOTA가 1 - (FN + FP + IDSW) / GT로 정의될 때 음수가 나올 수 있는 조건과 해석 방법을 설명해줘."
2. "Ray-Casting 다각형 내부 판정에서 꼭짓점을 정확히 지나는 경계 케이스를 안전하게 처리하는 코드를 작성해줘."
3. "마할라노비스 게이팅 임계값(`chi2` 95% 분위수)을 자유도 2와 4에서 비교하고 트래킹 정밀도에 미치는 영향을 정리해줘."

## 5. 핵심 체크리스트 & 실무 팁

- [ ] 컬러 히스토그램을 L1/L2 정규화하여 조명·패치 크기 변화에 민감하지 않게 했는가?
- [ ] 마할라노비스 공분산 행렬이 특이해질 때 `pinv` 또는 정규화(`eps * I`) 폴백을 적용했는가?
- [ ] 가상선 통과 판정에서 동일 객체가 경계에서 떨릴 때 중복 카운팅을 방지할 쿨다운/상태를 고려했는가?
- [ ] 실무 팁: MOTA는 검출 성능(FN, FP)에 크게 좌우되므로, 연관 품질을 정밀하게 보려면 Ch04의 IDF1/HOTA 지표를 함께 추적하세요.

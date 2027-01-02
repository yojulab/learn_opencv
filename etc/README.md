# `etc/` — 레거시 스크립트 및 주제 외 자료 아카이브 (`learn_opencv`)

> 상위 허브: [README.md](../README.md) | 신규 커리큘럼: [chapters/README.md](../chapters/README.md)

표준 저장소 구조(`chapters/`, `docs/`, `shared/`, `data/`, `dockers/`, `tests/`, `etc/`)를 깔끔하게 유지하기 위해, 이전 버전의 원본 스크립트·레거시 챕터·주제 외 보조 데이터를 `etc/` 하위에 안전하게 아카이브했습니다.

## 1. 아카이브 구조

```mermaid
flowchart TD
    ETC["etc/"] --> LEG["legacy_chapters/ · legacy_scripts/ · legacy_shared/"]
    ETC --> DAT["legacy_data_v2/ · legacy_datasets/"]
    ETC --> OTH["machine_learning/ · with_IOT/ · networks/ · ownhaar/ · scratch/"]
```

## 2. 보관 디렉터리별 설명

| 경로 | 주요 내용 | 비고 |
| :--- | :--- | :--- |
| `legacy_chapters/` | 이전 버전의 단계별 OpenCV 실습 챕터 | 참고·비교용 보관 |
| `legacy_scripts/` | `basic/`, `processing/`, `detection/` 구 스크립트 | 신규 `ch01`~`ch06`으로 재구성 완료 |
| `legacy_shared/` | 이전 공용 헬퍼 모듈 | 현행 `shared/` 패키지로 대체 |
| `legacy_data_v2/` | 이전 버전 샘플 시퀀스·포즈 데이터 | 현행 `data/generate_synthetic_assets.py`로 대체 |
| `legacy_datasets/` | 과거 ML/이미지 테스트 데이터(`mnist_own_5.png`, `cats/dogs` 등) | 본 과정 범위 외 |
| `machine_learning/` | Pygame 강화학습, 구버전 TensorFlow 예제 | 본 과정 범위 외 |
| `with_IOT/` | 라즈베리파이 `picamera`, SMTP, Flask MJPEG 구 예제 | FastAPI MJPEG(`ch06`)로 현대화 |
| `networks/` | UDP/ROS 카메라 소켓 실험 코드 | 참고용 보관 |
| `ownhaar/` | Haar 학습용 크롤링 스크립트 | 본 과정 범위 외 |
| `scratch/` | 루트에 있던 일회성 테스트 파일 | 정리·격리 |

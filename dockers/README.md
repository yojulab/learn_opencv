# `dockers/` — Head / Headless 이중화 & 공통 Docker Compose 가이드

> 상위 허브: [README.md](../README.md) | 환경별 설정: [docs/head_vs_headless_setup.md](../docs/head_vs_headless_setup.md)

`learn_opencv`는 기존 공통 컨테이너(`app`)와 더불어 OpenCV GUI 충돌을 원천 차단하는 **`head`(`opencv-python`) / `headless`(`opencv-python-headless`) 분리 프로필**을 제공합니다.

## 1. Docker 프로필 전환 구조

```mermaid
flowchart LR
    DC["docker-compose.yml"] --> APP["profile: app (공통 컨테이너)"]
    DC --> HEAD["profile: head (Dockerfile.head / GUI)"]
    DC --> HL["profile: headless (Dockerfile.headless / CI·MJPEG)"]
```

## 2. 프로필별 비교

| 프로필 | Dockerfile | OpenCV 패키지 | 주요 용도 | 기본 `VIEW_MODE` |
| :--- | :--- | :--- | :--- | :---: |
| `app` | `Dockerfile.app` | `opencv-python` | 공통 실습 볼륨(`/apps`) 연동 | `auto` |
| `head` | `Dockerfile.head` | `opencv-python` + GTK3/X11 | Windows(WSLg/VcXsrv)·macOS(XQuartz) `imshow()` 창 표시 | `head` |
| `headless` | `Dockerfile.headless` | `opencv-python-headless` | 경량 서버·CI·FastAPI MJPEG 스트리밍(`:8000`) | `headless` |

## 3. 실행 예시

```bash
# Headless 경량 서버 / CI 검증
docker compose -f dockers/docker-compose.yml --profile headless up -d --build
docker compose -f dockers/docker-compose.yml exec opencv_headless pytest -v

# Head (GUI / X11) 실행
docker compose -f dockers/docker-compose.yml --profile head up -d --build
```

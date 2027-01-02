# Part 2 공통 Docker Compose 가이드 (`part2_dl`)

Part 2의 **5개 저장소는 단일 Docker 이미지(`yojulab/part2-dl-lab:latest`), 단일 컨테이너(`part2_dl_app`), 공유 볼륨(`part2_dl_apps:/apps`)**을 함께 사용합니다.

- **핵심 패키지 버전 정렬**: `Python 3.12` · `NumPy >= 2.2.6` · `PyTorch >= 2.16.0` · `OpenCV >= 5.1.0.95` · **`AlbumentationsX >= 2.7.0`**
- **Label Studio (pip 설치)**: [공식 가이드](https://github.com/HumanSignal/label-studio#install-locally-with-pip) 방식으로 컨테이너 내 격리 환경(`/opt/label-studio`)에 설치하고 `/usr/local/bin/label-studio`에 연결해 **`http://localhost:8080`** 으로 자동 기동합니다.

```mermaid
flowchart LR
    Host["호스트 브라우저 및 IDE"] --> P8080["포트 8080: Label Studio"]
    Host --> P8000["포트 8000: FastAPI / MJPEG"]
    subgraph Container["part2_dl_app (yojulab/part2-dl-lab:latest)"]
        SysPy["시스템 Python: OpenCV 5.1 + AlbumentationsX + PyTorch"]
        LS["/opt/label-studio: pip 설치 label-studio"]
        Vol["공유 볼륨 /apps (5개 저장소 + .label-studio 데이터)"]
    end
    P8080 --> LS
    P8000 --> SysPy
    LS --> Vol
    SysPy --> Vol
```

## 1. 최초 1회 설치 및 추가 저장소 클론

| 작업 | 명령어 | 설명 |
| :--- | :--- | :--- |
| 최초 설치 및 기동 | `./run.sh --profile app up -d --build` | 컨테이너 빌드 + Label Studio 자동 시작 |
| 추가 저장소 클론 | `./run.sh clone <저장소명>` | `/apps/<저장소명>`에 클론 및 OpenCV 5.1/AlbumentationsX 정렬 |
| Label Studio 제어 | `./run.sh label-studio [start\|stop\|status\|logs]` | 컨테이너 내부 Label Studio 프로세스 관리 |
| 테스트 실행 | `./run.sh test <저장소명>` | 컨테이너 내부 `pytest -v` 실행 |
| 셸 진입 | `./run.sh shell <저장소명>` | `/apps/<저장소명>` bash 진입 |
| 중지 (데이터 유지) | `./run.sh down` | 볼륨(`part2_dl_apps`)과 `.label-studio` DB 유지 |

## 2. AlbumentationsX 버전 확인

`albumentations`(구 2.0.8)는 아카이브되었으며 **`albumentationsx`**가 후속 패키지입니다. Python 코드의 import 경로는 기존과 동일하게 `import albumentations as A`를 사용합니다.

```bash
docker exec part2_dl_app pip list | grep -E -i "albumentations|opencv|torch|numpy"
docker exec part2_dl_app python3 -c "import cv2, albumentations as A; print(cv2.__version__, A.__version__)"
```

## 3. Label Studio 브라우저 실행 및 샘플 데이터 가져오기

1. 브라우저에서 **`http://localhost:8080`** 에 접속합니다.
2. **Sign Up**으로 계정을 생성하거나 기존 계정으로 로그인합니다.
3. **Create Project** → 프로젝트 이름 입력 → **Data Import** 탭에서 아래 샘플 JSON URI를 추가합니다.
   - 샘플 URI: `https://data.heartex.net/q/ff4068c9dd.json`
4. **Labeling Setup**에서 이미지/텍스트 템플릿을 선택한 뒤 **Save**를 눌러 태스크 목록을 확인합니다.

## 5. 단일 컨테이너·패키지 정렬 이유 및 운영 한계

- **왜 통합 Compose 환경을 쓰는가**: 로컬 OS별로 `opencv-python`과 `opencv-python-headless` 혼재 충돌, 구 `albumentations` 버전 불일치, Label Studio 의존성 충돌이 잦습니다.
- **해결점**: `OpenCV 5.1`·`AlbumentationsX`·`PyTorch` 시스템 환경과 `/opt/label-studio` 격리 환경을 한 이미지에 정렬하고 공유 볼륨(`/apps`)으로 실습·라벨링 데이터를 유지합니다.
- **운영 전환 시 한계**: 학습·개발 편의용 단일 컨테이너 구성이므로, 실제 운영에서는 GUI(X11)를 제외한 경량 `headless` 추론 이미지 분리, GPU 드라이버/시크릿 관리, 리소스 제한·오토스케일링이 필요합니다.

## 6. Windows OS / WSL2 / macOS GUI(`cv2.imshow`) 설정

| 환경 변수 | 기본값 | 설명 |
| :--- | :---: | :--- |
| `DISPLAY` | `host.docker.internal:0.0` | Windows VcXsrv(XLaunch) 기본값 (WSLg/Linux는 `:0`) |
| `LECTURE_VISUAL_MODE` | `auto` | `auto`(X11 연결 시 GUI 표시 + 파일 저장), `off`(저장 전용) |
| `LABEL_STUDIO_PORT` | `8080` | 호스트 및 컨테이너 Label Studio 웹 포트 |
| `LABEL_STUDIO_AUTOSTART` | `true` | 컨테이너 시작 시 Label Studio 자동 실행 여부 |

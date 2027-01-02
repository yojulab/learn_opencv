# Head vs Headless 환경 설정 가이드

> 상위 허브: [learn_opencv](../README.md) · 관련 챕터: [ch01](../chapters/ch01_basics_and_viewer/README.md) · 트러블슈팅: [troubleshooting_opencv.md](./troubleshooting_opencv.md)

OpenCV 실습 저장소는 로컬 GUI(Head)와 서버·Docker·Colab·CI(Headless) 환경을 모두 지원합니다.
`shared.viewer.resolve_view_mode()`가 디스플레이 가용성을 자동 점검해 크래시 없이 파일 저장과 창 출력을 전환합니다.

## 1. 뷰 모드 결정 흐름

```mermaid
flowchart TD
    A["요청: --view-mode / VIEW_MODE"] --> B{"값 확인"}
    B -->|headless| C["파일 저장 + Matplotlib Agg"]
    B -->|auto / head| D{"has_gui_display()"}
    D -->|True| E["cv2.imshow 창 + 파일 저장"]
    D -->|False| C
```

## 2. 플랫폼별 설정 비교 표

| 환경 | 권장 OpenCV 패키지 | 디스플레이 백엔드 | 핵심 설정 | 비고 |
| :--- | :--- | :--- | :--- | :--- |
| Windows WSL2 (WSLg) | `opencv-python` | WSLg 내장 Wayland/X11 | 기본 `DISPLAY=:0` 확인 | 별도 X 서버 불필요 |
| Windows Docker (VcXsrv) | `opencv-python` | VcXsrv (XLaunch) | `Disable access control` 체크 + `DISPLAY=host.docker.internal:0.0` | 방화벽 TCP 6000 허용 필요 |
| macOS (XQuartz) | `opencv-python` | XQuartz (Docker 사용 시) | `xhost +localhost` + `DISPLAY=host.docker.internal:0` | 로컬 네이티브는 Cocoa 사용 |
| Google Colab | `opencv-python-headless` | 없음 (노트북 인라인) | `--view-mode headless` 또는 `notebook_inline=True` | `cv2.imshow()` 직접 호출 금지 |
| Docker / CI (Headless) | `opencv-python-headless` | 없음 (`Agg` 백엔드) | `VIEW_MODE=headless` | 이미지 크기 경량, 안정적 |

## 3. 플랫폼별 빠른 설정 명령

### Windows (WSLg / VcXsrv)

```powershell
# VcXsrv 실행 후 PowerShell 또는 Docker 실행 시
$env:DISPLAY = "host.docker.internal:0.0"
$env:VIEW_MODE = "auto"
```

### macOS (XQuartz + Docker)

```bash
# XQuartz 실행 후 Settings -> Security -> Allow connections from network clients 활성화
xhost +localhost
export DISPLAY=host.docker.internal:0
export VIEW_MODE=auto
```

### Google Colab / CI / Headless Docker

```bash
export VIEW_MODE=headless
python chapters/ch01_basics_and_viewer/L2_practice/L2_01_env_and_viewer_diag.py --view-mode headless
```

## 4. 패키지 단일화 원칙

`opencv-python`과 `opencv-python-headless`를 **동시에 설치하지 마세요**.
환경 전환 시에는 기존 패키지를 모두 제거한 뒤 하나만 설치합니다.

```bash
pip uninstall -y opencv-python opencv-python-headless opencv-contrib-python opencv-contrib-python-headless
# GUI 환경
pip install "opencv-python>=4.10.0"
# 또는 서버/CI 환경
pip install "opencv-python-headless>=4.10.0"
```

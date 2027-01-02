# OpenCV 트러블슈팅 가이드

> 상위 허브: [learn_opencv](../README.md) · 환경 설정: [head_vs_headless_setup.md](./head_vs_headless_setup.md)

자주 발생하는 OpenCV 환경 충돌, 한글 폰트 깨짐, 동영상 FourCC 코덱 오류를 증상별로 정리했습니다.

## 1. 진단 워크플로우

```mermaid
flowchart LR
    A["오류 발생"] --> B["L2_01_env_and_viewer_diag.py 실행"]
    B --> C{"conflict == True?"}
    C -->|Yes| D["단일 OpenCV 패키지로 재설치"]
    C -->|No| E{"한글 깨짐 / 코덱 오류?"}
    E -->|한글| F["Pillow 폰트 경로 확인"]
    E -->|코덱| G["mp4v / avc1 / XVID 폴백"]
```

## 2. 대표 오류 및 해결 요약 표

| 오류 / 증상 | 주요 원인 | 즉시 해결책 |
| :--- | :--- | :--- |
| `namedWindowImpl` / `The function is not implemented` | `opencv-python`과 `opencv-python-headless` 동시 설치 또는 HighGUI 없는 빌드 | 기존 OpenCV 4종 모두 `pip uninstall` 후 목적에 맞는 1종만 재설치 |
| 한글 텍스트가 `???` 또는 네모 박스로 표시 | `cv2.putText()`의 ASCII 전용 제약 또는 Linux/Docker 내 한글 폰트 누락 | `shared.grid_utils.draw_korean_text()` 사용 + 나눔/Noto 폰트 설치 |
| `VideoWriter` 저장 파일이 0KB이거나 재생 불가 | 플랫폼에 없는 FourCC 코덱(`H264`, `avc1` 등) 또는 해상도/타입 불일치 | `mp4v` / `MJPG` 폴백 적용, 프레임 `shape == (H, W, 3)`·`uint8` 확인 |
| `cv2.imread()`가 예외 없이 `None` 반환 | 경로 오타, 권한 부족, Windows 한글 경로 인코딩 문제 | `Path.exists()` 확인 후 필요 시 `np.fromfile` + `cv2.imdecode` 사용 |
| Matplotlib 이미지 색상이 파랗게 반전 | `BGR` 배열을 `RGB` 변환 없이 `plt.imshow()`에 전달 | `shared.grid_utils.bgr_to_rgb()` 변환 후 시각화 |

## 3. `namedWindowImpl` 패키지 충돌 해결

`diagnose_opencv_env()` 출력에서 `conflict: true`가 보이면 다음과 같이 정리합니다.

```bash
pip uninstall -y opencv-python opencv-python-headless opencv-contrib-python opencv-contrib-python-headless
pip install "opencv-python-headless>=4.10.0"   # Headless 서버 기준
# GUI가 필요한 로컬 데스크톱이면 대신 opencv-python 설치
```

## 4. 한글 Pillow 폰트 설치 (Ubuntu / Debian Docker)

`shared.grid_utils.FONT_CANDIDATES`는 다음 순서로 시스템 폰트를 탐색합니다.

1. macOS: `AppleSDGothicNeo.ttc`, `AppleGothic.ttf`
2. Linux: `NanumGothic.ttf`, `NotoSansCJK-Regular.ttc`
3. Windows: `malgun.ttf`
4. 폴백: `DejaVuSans.ttf` (영문 전용)

Docker/Linux에서 한글이 네모로 보이면 아래 패키지를 설치하세요.

```bash
apt-get update && apt-get install -y --no-install-recommends fonts-nanum
fc-cache -fv
```

## 5. FourCC 코덱 호환성 체크리스트

- 컨테이너 내부 기본 안전 코덱은 **`mp4v`**(`.mp4`) 또는 **`MJPG`**(`.avi`)입니다.
- 웹 브라우저 재생이 필요할 때는 `avc1`/`H264` 지원 여부를 확인하거나 `ffmpeg -vcodec libx264`로 후처리 변환합니다.
- `writer.write(frame)` 호출 전 항상 `frame.shape[:2] == (height, width)` 및 `frame.dtype == np.uint8` 여부를 검증하고, `try ... finally: writer.release()` 패턴으로 파일 손상을 방지하세요.

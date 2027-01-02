# `shared/` — 공통 설정·뷰어 어댑터·비디오 I/O 유틸리티

> 상위 허브: [README.md](../README.md) | 실습 코드: [chapters/README.md](../chapters/README.md)

`shared/` 패키지는 전 챕터(`ch01`~`ch07`) 실습 코드가 공통으로 재사용하는 경로 탐색, Head/Headless 뷰어 전환, 이미지 비교 그리드·한글 폰트 오버레이, 안전한 비디오 I/O 컨텍스트 매니저를 제공합니다.

## 1. 모듈 의존 흐름

```mermaid
flowchart LR
    CFG["config.py (경로·시드·VIEW_MODE)"] --> VIEW["viewer.py (Head/Headless 어댑터)"]
    CFG --> CH["chapters/ch01~ch07"]
    VIEW --> CH
    GRID["grid_utils.py (BGR↔RGB·한글)"] --> CH
    VID["video_io.py (VideoCapture/Writer)"] --> CH
```

## 2. 모듈별 역할 및 핵심 심볼

| 모듈 | 역할 | 주요 상수 / 함수 |
| :--- | :--- | :--- |
| [`config.py`](./config.py) | 저장소 루트 탐색, 경로 상수, 난수 시드 고정, 출력 디렉터리 생성 | `REPO_ROOT`, `SAMPLES_DIR`, `OUTPUT_DIR`, `DEFAULT_VIEW_MODE`, `set_seed()`, `get_output_dir()` |
| [`viewer.py`](./viewer.py) | OpenCV `head`/`headless` 패키지 혼재 진단 및 안전한 창 표시/파일 저장 자동 분기 | `diagnose_opencv_env()`, `_has_highgui_backend()` |
| [`grid_utils.py`](./grid_utils.py) | BGR→RGB 변환, uint8 3채널 정규화, 2×2 비교 그리드 및 Pillow 한글 텍스트 렌더링 | `bgr_to_rgb()`, `ensure_bgr()`, `FONT_CANDIDATES` |
| [`video_io.py`](./video_io.py) | `VideoCapture` 메타데이터 추출 및 자동 `release()` 보장 컨텍스트 매니저 | `VideoMeta`, `read_video_meta()`, `open_video_capture()` |

## 3. 공통 모듈화 이유 및 운영 환경 한계

- **왜 `shared/`로 분리했는가**: 각 실습 스크립트가 경로 탐색·GUI 가드·한글 폰트·`VideoCapture.release()`를 중복 구현하면 `opencv-python`/`headless` 혼재 크래시, 한글 `???` 깨짐, 카메라 핸들 누수가 반복됩니다.
- **해결점**: 환경 진단(`viewer.py`), `BGR↔RGB`·한글 오버레이(`grid_utils.py`), 안전한 비디오 컨텍스트(`video_io.py`), 재현 시드·출력 경로(`config.py`)를 단일 진실 원천(SSOT)으로 표준화했습니다.
- **실무/프로덕션 전환 시 한계**: 로컬 파일·단일 프로세스 기준 경량 유틸리티이므로 RTSP 재연결 백오프, 분산 로깅, 비동기 GPU 버퍼 풀, 컨테이너 헬스체크는 상위 서비스 계층에서 별도 보강해야 합니다.

## 4. 설치 및 임포트 예시

```bash
pip install -e ".[headless,dev]"
```

```python
from shared.config import SAMPLES_DIR, get_output_dir, set_seed
from shared.grid_utils import bgr_to_rgb, ensure_bgr
from shared.video_io import open_video_capture, read_video_meta
from shared.viewer import diagnose_opencv_env
```

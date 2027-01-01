# Part 2 공통 Docker Compose 가이드 (`part2_dl`)

Part 2의 **5개 저장소는 단일 Docker 이미지(`yojulab/part2-dl-lab:latest`)와 단일 컨테이너(`part2_dl_app`) 및 공유 볼륨(`part2_dl_apps:/apps`)**을 함께 사용합니다.

- **첫 번째 저장소**(`learn_cv_preprocessing`)에서만 최초 1회 컨테이너를 설치합니다.
- **두 번째 저장소부터**는 컨테이너를 다시 빌드하지 않고 `/apps/<저장소명>`에 **`git clone`** 해서 바로 실행합니다.
- Antigravity IDE 연동을 위한 **`procps`** 및 OpenCV `cv2.imshow()`/`matplotlib` GUI 출력을 위한 **`libgl1`, `libglib2.0-0`, `libsm6`, `libxext6`, `libxrender1`, X11/XCB** 패키지가 기본 설치되어 있습니다.

## 1. 최초 1회 설치 (첫 번째 저장소: `learn_cv_preprocessing`)

```bash
cd learn_cv_preprocessing/dockers
./run.sh --profile app up -d --build
./run.sh test learn_cv_preprocessing
```

## 2. 두 번째 저장소부터 `git clone`으로 추가 실행

```bash
./run.sh clone learn_dl_cnn_core
./run.sh clone learn_detection_tracking
./run.sh clone learn_opencv
./run.sh clone learn_optimization_mlops

# 각 저장소 테스트 및 개별 스크립트 실행
./run.sh test learn_dl_cnn_core
./run.sh shell learn_opencv
# 컨테이너 내부: python chapters/ch01_beginner_low_pixel_window_and_drawing/01_beginner.py
```

## 3. 공통 관리 명령어

- 컨테이너 목록/상태: `./run.sh ps`
- 중지 (클론된 `/apps` 볼륨 유지): `./run.sh down`
- 볼륨 포함 완전 초기화: `./run.sh down -v`
- `permission denied` 발생 시: `chmod +x dockers/run.sh`

## 4. Windows OS / WSL2 / macOS에서 `cv2.imshow()` & `matplotlib` GUI 창 보기 설정

컨테이너의 `shared/cv_backend.py`는 X11 서버가 열려 있으면 자동으로 `cv2.imshow()` 창을 띄우고, 없으면 크래시 없이 `data/outputs/*.png`로 저장합니다.

### ① Windows OS + VcXsrv (XLaunch) 권장 설정
1. [VcXsrv](https://sourceforge.net/projects/vcxsrv/) 설치 후 **XLaunch** 실행
2. `Multiple windows` → `Display number: 0` → `Start no client` → **`Disable access control` 반드시 체크** → 완료
3. `dockers/.env.docker` 기본값(`DISPLAY=host.docker.internal:0.0`, `QT_X11_NO_MITSHM=1`, `LIBGL_ALWAYS_INDIRECT=1`)으로 바로 실행:
   ```bash
   ./run.sh shell learn_opencv
   python chapters/ch01_beginner_low_pixel_window_and_drawing/step01_read_write_and_imshow_window.py
   ```
4. Windows 방화벽 팝업이 뜨면 **개인/공용 네트워크 허용**을 선택하세요.

### ② Windows 11 WSL2 (WSLg) 사용 시
- 별도 XLaunch 없이 `dockers/.env.docker`에서 `DISPLAY=:0`으로 변경한 뒤 `./run.sh --profile app up -d`를 실행합니다.

### ③ 시각화 제어 환경 변수
| 변수 | 기본값 | 설명 |
| :--- | :---: | :--- |
| `LECTURE_VISUAL_MODE` | `auto` | `auto`(X11 연결 시 `imshow` + PNG 저장), `off`(PNG 저장 전용) |
| `LECTURE_WAITKEY_MS` | `1500` | `imshow` 창 유지 시간(ms). `0`이면 아무 키나 누를 때까지 대기 |
| `DISPLAY` | `host.docker.internal:0.0` | Windows VcXsrv 기본 주소 (WSLg/Linux는 `:0`) |

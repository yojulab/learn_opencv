# Part 2 공통 Docker Compose 가이드 (`part2_dl`)

Part 2의 **5개 저장소는 단일 Docker 이미지(`yojulab/part2-dl-lab:latest`)와 단일 컨테이너(`part2_dl_app`) 및 공유 볼륨(`part2_dl_apps:/apps`)**을 함께 사용합니다.

- **첫 번째 저장소**(`learn_computervision`)에서만 최초 1회 컨테이너를 설치합니다.
- **두 번째 저장소부터**는 컨테이너를 다시 빌드하지 않고 `/apps/<저장소명>`에 **`git clone`** 해서 바로 실행합니다.

## 1. 최초 1회 설치 (첫 번째 저장소: `learn_computervision`)

```bash
cd learn_computervision/dockers
./run.sh --profile app up -d --build
./run.sh test learn_computervision
```

## 2. 두 번째 저장소부터 `git clone`으로 추가 실행

```bash
./run.sh clone learn_deeplearning
./run.sh clone learn_vision_recognition
./run.sh clone learn_opencv
./run.sh clone learn_jetbot

# 각 저장소 테스트 및 개별 스크립트 실행
./run.sh test learn_deeplearning
./run.sh shell learn_opencv
# 컨테이너 내부: python chapters/ch01_classic_motion_kalman_sort/01_beginner.py
```

## 3. 공통 관리 명령어

- 컨테이너 목록/상태: `./run.sh ps`
- 중지 (클론된 `/apps` 볼륨 유지): `./run.sh down`
- 볼륨 포함 완전 초기화: `./run.sh down -v`
- `permission denied` 발생 시: `chmod +x dockers/run.sh`

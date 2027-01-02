#!/usr/bin/env bash
# ============================================================
# Unified Part 2 Docker Compose Runner (part2_dl)
# 사용법:
#   ./run.sh --profile app up -d --build        # 파트 첫 저장소에서 최초 1회 설치
#   ./run.sh clone <repo_name_or_url> [branch]  # 두 번째 저장소부터 /apps 내 git clone
#   ./run.sh label-studio [start|stop|status|logs] # 컨테이너 내 Label Studio 제어
#   ./run.sh test [repo_name]                   # 컨테이너 내 pytest -v 실행
#   ./run.sh shell [repo_name]                  # 컨테이너 /apps (또는 저장소) bash 진입
#   ./run.sh down                               # 컨테이너 중지
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -f ".env.docker" ]]; then
  echo "[ERROR] dockers/.env.docker 파일이 없습니다." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1091
source ".env.docker"
set +a

PROJECT_NAME="${PROJECT_NAME:-part2_dl}"
INIT_REPO_NAME="${INIT_REPO_NAME:-}"
APP_CONTAINER="${PROJECT_NAME}_app"
LS_PORT="${LABEL_STUDIO_PORT:-8080}"

if docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD=(docker compose)
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE_CMD=(docker-compose)
else
  echo "[ERROR] 'docker compose' 또는 'docker-compose'가 설치되어 있지 않습니다." >&2
  exit 1
fi

cmd="${1:-}"
case "$cmd" in
  clone)
    target="${2:-}"
    branch="${3:-main}"
    if [[ -z "$target" ]]; then
      echo "사용법: ./run.sh clone <repo_name_or_url> [branch]" >&2
      exit 1
    fi
    if [[ "$target" == http* || "$target" == git@* ]]; then
      repo_url="$target"
      repo_name="$(basename "$target" .git)"
    else
      repo_name="$target"
      repo_url="https://github.com/yojulab/${repo_name}.git"
    fi
    echo ">>> [Docker] Cloning ${repo_url} (branch=${branch}) -> ${APP_CONTAINER}:/apps/${repo_name}"
    docker exec "$APP_CONTAINER" bash -lc "
      if [ -d '/apps/${repo_name}/.git' ]; then
        echo '이미 클론되어 있습니다. 최신 상태 확인: /apps/${repo_name}'
        git -C '/apps/${repo_name}' status -sb
      else
        git clone -b '${branch}' '${repo_url}' '/apps/${repo_name}'
      fi
      if [ -f '/apps/${repo_name}/requirements.txt' ]; then
        pip install --no-cache-dir -r '/apps/${repo_name}/requirements.txt'
        pip uninstall -y albumentations opencv-python-headless || true
        pip install --no-cache-dir 'opencv-python>=5.1.0.95' 'albumentationsx>=2.7.0'
      fi
    "
    ;;
  label-studio)
    action="${2:-status}"
    case "$action" in
      start)
        docker exec "$APP_CONTAINER" bash -lc "
          export BASE_DATA_DIR=\${BASE_DATA_DIR:-/apps/.label-studio}
          mkdir -p "\$BASE_DATA_DIR"
          if pgrep -f 'label-studio' >/dev/null 2>&1; then
            echo 'Label Studio가 이미 실행 중입니다 (http://localhost:${LS_PORT})'
          else
            nohup /usr/local/bin/label-studio start --host 0.0.0.0 --port ${LS_PORT} --no-browser >"\$BASE_DATA_DIR/label-studio.log" 2>&1 &
            echo 'Label Studio 시작됨 -> http://localhost:${LS_PORT}'
          fi
        "
        ;;
      stop)
        docker exec "$APP_CONTAINER" bash -lc "pkill -f 'label-studio' || true; echo 'Label Studio 중지됨'"
        ;;
      logs)
        exec docker exec "$APP_CONTAINER" bash -lc "tail -n 60 /apps/.label-studio/label-studio.log"
        ;;
      status|*)
        docker exec "$APP_CONTAINER" bash -lc "pgrep -af 'label-studio' || echo 'Label Studio가 중지되어 있습니다.'"
        ;;
    esac
    ;;
  shell)
    repo_name="${2:-}"
    workdir="/apps"
    if [[ -n "$repo_name" ]]; then
      workdir="/apps/${repo_name}"
    fi
    exec docker exec -it -w "$workdir" "$APP_CONTAINER" bash
    ;;
  test)
    repo_name="${2:-$INIT_REPO_NAME}"
    if [[ -z "$repo_name" ]]; then
      echo "사용법: ./run.sh test <repo_name>" >&2
      exit 1
    fi
    exec docker exec -w "/apps/${repo_name}" "$APP_CONTAINER" pytest -v
    ;;
  *)
    exec "${COMPOSE_CMD[@]}" --env-file .env.docker "$@"
    ;;
esac

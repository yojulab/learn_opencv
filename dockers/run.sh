#!/usr/bin/env bash
# ============================================================
# Unified Part Docker Compose Runner (part2_dl / part3_llm)
# 사용법:
#   ./run.sh --profile app up -d --build   # 파트 첫 저장소에서 최초 1회 설치
#   ./run.sh clone <repo_name_or_url> [br] # 두 번째 저장소부터 /apps 내 git clone
#   ./run.sh test [repo_name]              # 컨테이너 내 pytest chapters -v 실행
#   ./run.sh shell [repo_name]             # 컨테이너 /apps (또는 저장소) bash 진입
#   ./run.sh down                          # 컨테이너 중지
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

PROJECT_NAME="${PROJECT_NAME:-part_lab}"
INIT_REPO_NAME="${INIT_REPO_NAME:-}"
APP_CONTAINER="${PROJECT_NAME}_app"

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
      fi
    "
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
    exec docker exec -w "/apps/${repo_name}" "$APP_CONTAINER" pytest chapters -v
    ;;
  *)
    exec "${COMPOSE_CMD[@]}" --env-file .env.docker "$@"
    ;;
esac

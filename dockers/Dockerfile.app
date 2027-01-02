FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Seoul \
    LANG=ko_KR.UTF-8 \
    LANGUAGE=ko_KR:ko \
    LC_ALL=ko_KR.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Antigravity IDE 연동(procps) + Label Studio 전용 venv(python3-venv)
# + OpenCV imshow()/Qt/X11 GUI 표시용 시스템 라이브러리
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl wget gcc g++ locales ca-certificates \
    procps python3-venv \
    libgl1 libglib2.0-0 libsm6 libxext6 libxrender1 \
    libx11-6 libx11-xcb1 libxcb1 libxcb-icccm4 libxcb-image0 \
    libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-shape0 \
    libxcb-shm0 libxcb-sync1 libxcb-xfixes0 libxcb-xinerama0 \
    libxcb-xkb1 libxkbcommon-x11-0 libxkbcommon0 \
    libfontconfig1 libfreetype6 libdbus-1-3 x11-xserver-utils \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone \
    && sed -i '/ko_KR.UTF-8/s/^# //g' /etc/locale.gen \
    && locale-gen ko_KR.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

# 가상환경(uv/venv) 없이 시스템 Python pip에 핵심 실습 패키지 설치
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir "torch>=2.16.0" --index-url https://download.pytorch.org/whl/cpu

ARG REPO_URL=https://github.com/yojulab/learn_cv_preprocessing.git
ARG GIT_BRANCH=main
ARG REPO_DIR=learn_cv_preprocessing

WORKDIR /apps
RUN git clone -b "${GIT_BRANCH}" "${REPO_URL}" "/apps/${REPO_DIR}" \
    && pip install --no-cache-dir -r "/apps/${REPO_DIR}/requirements.txt" \
    && pip uninstall -y albumentations opencv-python-headless || true \
    && pip install --no-cache-dir "opencv-python>=5.1.0.95" "albumentationsx>=2.7.0"

# Label Studio: 공식 pip 설치 가이드 기준 격리 환경(/opt/label-studio)에 설치 후 전역 심볼릭 링크
RUN python3 -m venv /opt/label-studio \
    && /opt/label-studio/bin/pip install --no-cache-dir --upgrade pip label-studio "sentry-sdk<3.0.0" \
    && ln -sf /opt/label-studio/bin/label-studio /usr/local/bin/label-studio

# 컨테이너 시작 시 Label Studio 백그라운드 자동 기동 엔트리포인트
RUN cat >/usr/local/bin/part2-entrypoint.sh <<'EOS'
#!/usr/bin/env bash
set -e
export BASE_DATA_DIR="${BASE_DATA_DIR:-/apps/.label-studio}"
mkdir -p "$BASE_DATA_DIR"
if [ "${LABEL_STUDIO_AUTOSTART:-true}" = "true" ]; then
  if ! pgrep -f "label-studio" >/dev/null 2>&1; then
    nohup /usr/local/bin/label-studio start \
      --host 0.0.0.0 \
      --port "${LABEL_STUDIO_PORT:-8080}" \
      --no-browser >"$BASE_DATA_DIR/label-studio.log" 2>&1 &
  fi
fi
exec "$@"
EOS
RUN chmod +x /usr/local/bin/part2-entrypoint.sh

EXPOSE 8080 8000
ENTRYPOINT ["/usr/local/bin/part2-entrypoint.sh"]
CMD ["tail", "-f", "/dev/null"]

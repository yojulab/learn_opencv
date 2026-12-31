FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Seoul \
    LANG=ko_KR.UTF-8 \
    LANGUAGE=ko_KR:ko \
    LC_ALL=ko_KR.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Antigravity IDE 연동(procps) + OpenCV imshow()/Qt/X11 GUI 표시용 시스템 라이브러리
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl wget gcc g++ locales ca-certificates \
    procps \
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

# 가상환경(uv/venv) 없이 시스템 Python에 requirements.txt 직접 설치
RUN pip install --no-cache-dir --upgrade pip
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && rm -f /tmp/requirements.txt

ARG REPO_URL=https://github.com/yojulab/learn_computervision.git
ARG GIT_BRANCH=main
ARG REPO_DIR=learn_computervision

WORKDIR /apps
RUN git clone -b "${GIT_BRANCH}" "${REPO_URL}" "/apps/${REPO_DIR}"

CMD ["tail", "-f", "/dev/null"]

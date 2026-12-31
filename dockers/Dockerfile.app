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

RUN pip install --no-cache-dir --upgrade pip uv

# Part 2 (5 repos) unified dependencies: GUI-enabled opencv-python + matplotlib included
RUN uv pip install --system --no-cache \
    "numpy>=1.26.0" \
    "scipy>=1.12.0" \
    "pillow>=10.0.0" \
    "opencv-python>=4.10.0,<5.0.0" \
    "matplotlib>=3.8.0" \
    "pydantic>=2.7.0" \
    "python-dotenv>=1.0.1" \
    "httpx>=0.27.0" \
    "fastapi>=0.110.0" \
    "uvicorn>=0.28.0" \
    "pyyaml>=6.0.1" \
    "pytest>=8.2.0"

ARG REPO_URL=https://github.com/yojulab/learn_computervision.git
ARG GIT_BRANCH=main
ARG REPO_DIR=learn_computervision

WORKDIR /apps
RUN git clone -b "${GIT_BRANCH}" "${REPO_URL}" "/apps/${REPO_DIR}"

CMD ["tail", "-f", "/dev/null"]

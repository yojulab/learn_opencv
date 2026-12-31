FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Seoul \
    LANG=ko_KR.UTF-8 \
    LANGUAGE=ko_KR:ko \
    LC_ALL=ko_KR.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl wget gcc g++ libglib2.0-0 locales ca-certificates \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime \
    && echo $TZ > /etc/timezone \
    && sed -i '/ko_KR.UTF-8/s/^# //g' /etc/locale.gen \
    && locale-gen ko_KR.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --upgrade pip uv

# Part 2 (5 repos) unified dependencies installed globally so any cloned repo runs immediately
RUN uv pip install --system --no-cache \
    "numpy>=1.26.0" \
    "scipy>=1.12.0" \
    "pillow>=10.0.0" \
    "opencv-python-headless>=4.9.0" \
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

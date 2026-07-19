# stage 1: build .venv 
# 베이스 이미지
FROM python:3.11 AS builder

# 필수 패키지 설치
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl build-essential pkg-config \
    libmariadb3 libmariadb-dev gcc g++ musl-dev ffmpeg \
    libssl-dev libffi-dev python3-dev libsndfile1 libsndfile1-dev \
    && rm -rf /var/lib/apt/lists/*

# 작업 디렉토리 설정 &&uv 설치
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock requirements.txt ./

# Ensure pip/wheel/setuptools are up-to-date and install requirements
RUN python -m pip install --upgrade pip setuptools wheel && \
    python -m pip install --no-cache-dir -r requirements.txt

COPY . .

# stage 2: 

FROM python:3.11 AS mintybot

WORKDIR /app

COPY --from=builder /app /app

# Create necessary directories with proper permissions
RUN mkdir -p /app/music /app/tts /app/tmp /app/hf_cache /app/torch_cache && \
    chmod -R 755 /app/music /app/tts /app/tmp /app/hf_cache /app/torch_cache

USER root
# Ensure ffmpeg/ffprobe are available at runtime for yt-dlp/postprocessing.
# fonts-nanum: Hangul-capable font for level card rendering (Pillow).
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-nanum \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies into the final image runtime
COPY --from=builder /app/requirements.txt /app/requirements.txt
## Install requirements in the runtime image to ensure imports resolve
RUN python -m pip install --upgrade pip setuptools wheel && \
    python -m pip install --no-cache-dir -r /app/requirements.txt

# Create non-root user with home directory
RUN groupadd -r mintybot && useradd -r -g mintybot -d /app mintybot

# Set ownership of entire app directory
RUN chown -R mintybot:mintybot /app

USER mintybot

# Run application
CMD ["python", "main.py"]
# stage 1: build .venv 
# 베이스 이미지
FROM python:3.11 AS builder

# 필수 패키지 설치
RUN apt-get update && apt-get install -y curl build-essential pkg-config\
    libmariadb3 libmariadb-dev gcc g++ musl-dev

# 작업 디렉토리 설정 &&uv 설치
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen

COPY . .

# stage 2: 

FROM python:3.11 AS mintybot

WORKDIR /app

COPY --from=builder /app /app

# Create necessary directories with proper permissions
RUN mkdir -p /app/music /app/tts /app/tmp /app/hf_cache /app/torch_cache && \
    chmod -R 755 /app/music /app/tts /app/tmp /app/hf_cache /app/torch_cache

# Create non-root user with home directory
RUN groupadd -r mintybot && useradd -r -g mintybot -d /app mintybot

# Set ownership of entire app directory
RUN chown -R mintybot:mintybot /app

USER mintybot

# Run application
CMD [".venv/bin/python", "main.py"]

# syntax=docker/dockerfile:1
# TaskBoard image: slim Python base, runs as a non-root user, serves on port 8000.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# A dedicated user with no login shell and no root rights.
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app

# Dependencies first, so this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY gunicorn.conf.py wsgi.py ./
COPY taskboard ./taskboard
RUN mkdir -p /app/data && chown app:app /app/data

# Build details shown by /version. The pipelines pass these with --build-arg.
ARG GIT_COMMIT=unknown
ARG BUILD_NUMBER=local
ARG PIPELINE=local
ARG BUILD_TIME=unknown
ENV GIT_COMMIT=$GIT_COMMIT \
    BUILD_NUMBER=$BUILD_NUMBER \
    PIPELINE=$PIPELINE \
    BUILD_TIME=$BUILD_TIME \
    DATABASE_PATH=/app/data/taskboard.sqlite \
    PORT=8000

LABEL org.opencontainers.image.title="taskboard" \
      org.opencontainers.image.source="https://github.com/maimoona22/taskboard" \
      org.opencontainers.image.revision=$GIT_COMMIT

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4).status == 200 else 1)"]

CMD ["gunicorn", "--config", "gunicorn.conf.py", "wsgi:app"]

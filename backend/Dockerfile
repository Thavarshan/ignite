FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY src ./src

RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim-bookworm

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY pyproject.toml uv.lock ./
COPY src ./src

RUN groupadd --system ignite \
    && useradd --system --gid ignite --home-dir /app --shell /usr/sbin/nologin ignite

ENV PATH="/app/.venv/bin:$PATH"

USER ignite

EXPOSE 8000

# /up also checks the database, so an unready app is reported unhealthy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/up', timeout=4)"]

CMD ["ignite", "serve", "--host", "0.0.0.0", "--port", "8000"]

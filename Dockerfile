FROM node:22-bookworm-slim AS frontend

WORKDIR /web
COPY package.json package-lock.json ./
RUN npm ci
COPY vite.config.ts tsconfig.json ./
COPY src/ignite/resources ./src/ignite/resources
ARG VITE_API_URL=
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder

WORKDIR /app

COPY pyproject.toml uv.lock LICENSE hatch_build.py ./
COPY src ./src
COPY --from=frontend /web/public ./public

RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim-bookworm

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY pyproject.toml uv.lock ./
COPY src ./src
COPY --from=builder /app/public ./public

RUN groupadd --system ignite \
    && useradd --system --gid ignite --home-dir /app --shell /usr/sbin/nologin ignite \
    && mkdir -p /app/storage/logs \
    && chown -R ignite:ignite /app/storage

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/src"

USER ignite

EXPOSE 8000

# /up also checks the database, so an unready app is reported unhealthy.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/up', timeout=4)"]

CMD ["ignite", "serve", "--host", "0.0.0.0", "--port", "8000"]

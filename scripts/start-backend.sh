#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/backend"

if [ ! -d ".venv" ]; then
  echo "[start-backend] backend/.venv not found, running uv sync --dev"
  uv sync --dev
fi

HOST="${BACKEND_HOST:-127.0.0.1}"
PORT="${BACKEND_PORT:-8000}"
RELOAD="${BACKEND_RELOAD:-true}"

if [ "$RELOAD" = "true" ]; then
  exec uv run uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
fi

exec uv run uvicorn app.main:app --host "$HOST" --port "$PORT"

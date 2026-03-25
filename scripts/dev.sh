#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT/.run"
mkdir -p "$RUN_DIR"

BACKEND_LOG="$RUN_DIR/backend.log"
FRONTEND_LOG="$RUN_DIR/frontend.log"
BACKEND_PID_FILE="$RUN_DIR/backend.pid"
FRONTEND_PID_FILE="$RUN_DIR/frontend.pid"

if [ -f "$ROOT/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
  echo "[dev] loaded .env"
else
  echo "[dev] WARN: .env not found, continuing with current environment"
fi

is_running() {
  local pid="$1"
  kill -0 "$pid" >/dev/null 2>&1
}

cleanup_stale_pid() {
  local pid_file="$1"
  if [ -f "$pid_file" ]; then
    local pid
    pid="$(cat "$pid_file" 2>/dev/null || true)"
    if [ -n "$pid" ] && ! is_running "$pid"; then
      rm -f "$pid_file"
    fi
  fi
}

cleanup_stale_pid "$BACKEND_PID_FILE"
cleanup_stale_pid "$FRONTEND_PID_FILE"

if [ -f "$BACKEND_PID_FILE" ] || [ -f "$FRONTEND_PID_FILE" ]; then
  echo "[dev] ERROR: existing pid files detected in $RUN_DIR"
  echo "[dev] Please run: bash scripts/dev-stop.sh"
  exit 1
fi

echo "[dev] starting backend..."
nohup bash "$ROOT/scripts/start-backend.sh" >"$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!
echo "$BACKEND_PID" >"$BACKEND_PID_FILE"

echo "[dev] waiting for backend health..."
BACKEND_URL="http://${BACKEND_HOST:-127.0.0.1}:${BACKEND_PORT:-8000}"
for _ in $(seq 1 60); do
  if curl -fsS "$BACKEND_URL/health" >/dev/null 2>&1; then
    echo "[dev] backend ready: $BACKEND_URL"
    break
  fi
  sleep 1
done

if ! curl -fsS "$BACKEND_URL/health" >/dev/null 2>&1; then
  echo "[dev] ERROR: backend failed to become healthy"
  echo "[dev] check log: $BACKEND_LOG"
  exit 1
fi

echo "[dev] starting frontend..."
nohup bash "$ROOT/scripts/start-frontend.sh" >"$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!
echo "$FRONTEND_PID" >"$FRONTEND_PID_FILE"

echo "[dev] waiting for frontend url..."
FRONTEND_URL=""
for _ in $(seq 1 30); do
  if grep -q "Local:" "$FRONTEND_LOG" 2>/dev/null; then
    FRONTEND_URL="$(grep 'Local:' "$FRONTEND_LOG" | tail -n 1 | sed -E 's/.*Local:[[:space:]]*(http[^[:space:]]+).*/\1/')"
    break
  fi
  sleep 1
done

echo
echo "Opinion Radar started"
echo "  Backend : $BACKEND_URL"
if [ -n "$FRONTEND_URL" ]; then
  echo "  Frontend: $FRONTEND_URL"
else
  echo "  Frontend: check $FRONTEND_LOG"
fi
echo
echo "Logs:"
echo "  tail -f $BACKEND_LOG"
echo "  tail -f $FRONTEND_LOG"
echo
echo "Stop:"
echo "  bash scripts/dev-stop.sh"

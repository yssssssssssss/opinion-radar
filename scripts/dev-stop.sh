#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUN_DIR="$ROOT/.run"

stop_pid_file() {
  local pid_file="$1"
  local label="$2"
  if [ ! -f "$pid_file" ]; then
    echo "[dev-stop] $label not running"
    return
  fi
  local pid
  pid="$(cat "$pid_file" 2>/dev/null || true)"
  if [ -n "$pid" ] && kill -0 "$pid" >/dev/null 2>&1; then
    kill "$pid" >/dev/null 2>&1 || true
    echo "[dev-stop] stopped $label (pid=$pid)"
  else
    echo "[dev-stop] removed stale $label pid file"
  fi
  rm -f "$pid_file"
}

stop_pid_file "$RUN_DIR/frontend.pid" "frontend"
stop_pid_file "$RUN_DIR/backend.pid" "backend"

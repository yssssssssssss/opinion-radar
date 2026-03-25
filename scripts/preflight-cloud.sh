#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "[preflight] Opinion Radar cloud-prep check"

if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
  echo "[preflight] loaded .env"
fi

check_var() {
  local name="$1"
  if [ -n "${!name:-}" ]; then
    echo "[OK] $name is set"
  else
    echo "[WARN] $name is not set"
  fi
}

check_optional_with_default() {
  local name="$1"
  local fallback="$2"
  if [ -n "${!name:-}" ]; then
    echo "[OK] $name is set"
  else
    echo "[INFO] $name is not set, backend default will be used: $fallback"
  fi
}

check_file() {
  local path="$1"
  if [ -e "$path" ]; then
    echo "[OK] $path exists"
  else
    echo "[WARN] $path missing"
  fi
}

check_var OPINION_RADAR_LLM_API_KEY
check_var OPINION_RADAR_LLM_BASE_URL
check_var BACKEND_HOST
check_var BACKEND_PORT
check_optional_with_default CORS_ALLOW_ORIGINS "http://127.0.0.1:5173,http://localhost:5173"

check_file .env

if command -v opencli >/dev/null 2>&1; then
  echo "[OK] opencli found: $(command -v opencli)"
else
  echo "[WARN] opencli not found in PATH"
fi

if command -v curl >/dev/null 2>&1; then
  echo "[OK] curl found"
else
  echo "[WARN] curl missing"
fi

echo "[preflight] note: browser/cookie/opencli daemon still need target-machine real smoke"

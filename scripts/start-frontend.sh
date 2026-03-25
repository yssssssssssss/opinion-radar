#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/frontend"

if [ ! -d "node_modules" ]; then
  echo "[start-frontend] frontend/node_modules not found, running pnpm install"
  pnpm install
fi

exec pnpm dev --host 127.0.0.1 --port 5173

#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
export PORT="${PORT:-${APP_PORT:-8000}}"
export PYTHONPATH="$ROOT"
export POLYGLOT_PUBLIC_TRANSLATE="${POLYGLOT_PUBLIC_TRANSLATE:-1}"
export LIBRETRANSLATE_URL="${LIBRETRANSLATE_URL:-https://translate.adminforge.de}"
export POLYGLOT_ASYNC_JOBS="${POLYGLOT_ASYNC_JOBS:-0}"
if [ ! -d "$ROOT/apps/web/dist" ]; then
  (cd "$ROOT/apps/web" && npm install && npm run build)
fi
exec uvicorn apps.api.main:app --host 0.0.0.0 --port "$PORT" --timeout-keep-alive 75

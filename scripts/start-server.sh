#!/usr/bin/env bash
# Launch the bridge server
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [ -z "${VIBE_CODE_TOKEN:-}" ]; then
  echo "WARNING: VIBE_CODE_TOKEN is not set — running without authentication" >&2
fi

echo "Starting VibeCode bridge on ${VIBE_CODE_HOST:-0.0.0.0}:${VIBE_CODE_PORT:-8765}..."
cd "$PROJECT_ROOT/bridge"
exec python3 server.py

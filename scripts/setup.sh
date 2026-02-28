#!/usr/bin/env bash
# Full setup: generate token, install deps, install hook
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "=== Garmin VibeCode Setup ==="
echo

# 1. Generate auth token (if not already set)
if [ -z "${VIBE_CODE_TOKEN:-}" ]; then
  TOKEN=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
  echo "Generated auth token: $TOKEN"
  echo
  echo "Add these to your shell profile (~/.bashrc or ~/.zshrc):"
  echo "  export VIBE_CODE_TOKEN=\"$TOKEN\""
  echo "  export VIBE_CODE_BRIDGE_URL=\"http://127.0.0.1:8765\""
  echo
  export VIBE_CODE_TOKEN="$TOKEN"
else
  echo "Using existing VIBE_CODE_TOKEN from environment."
  echo
fi

# 2. Install bridge Python dependencies
echo "Installing bridge dependencies..."
pip install -r bridge/requirements.txt
echo

# 3. Install Claude Code hook
echo "Installing Claude Code hook..."
bash hooks/install-hooks.sh
echo

# 4. Summary
echo "=== Setup Complete ==="
echo
echo "Next steps:"
echo "  1. Add the exports above to your shell profile"
echo "  2. Start the bridge:  bash scripts/start-server.sh"
echo "  3. Start ngrok:       ngrok http 8765"
echo "  4. Configure the watch app with the ngrok URL + token"
echo "  5. Test with:         python3 simulator/watch_sim.py"

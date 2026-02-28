#!/usr/bin/env bash
# Merges the VibeCode PermissionRequest hook into ~/.claude/settings.json
set -euo pipefail

SETTINGS_FILE="$HOME/.claude/settings.json"
HOOK_SCRIPT="$(cd "$(dirname "$0")" && pwd)/permission-hook.py"

if [ ! -f "$HOOK_SCRIPT" ]; then
  echo "ERROR: cannot find $HOOK_SCRIPT" >&2
  exit 1
fi

mkdir -p "$(dirname "$SETTINGS_FILE")"

# Start from existing settings or empty object
if [ -f "$SETTINGS_FILE" ]; then
  SETTINGS=$(cat "$SETTINGS_FILE")
else
  SETTINGS='{}'
fi

# Build the hook entry
HOOK_CMD="python3 $HOOK_SCRIPT"
HOOK_ENTRY=$(cat <<EOJSON
{
  "type": "command",
  "command": "$HOOK_CMD"
}
EOJSON
)

# Use python3 (stdlib) to merge — avoids jq dependency
python3 -c "
import json, sys

settings = json.loads(sys.argv[1])
entry = json.loads(sys.argv[2])

hooks = settings.setdefault('hooks', {})
pr_hooks = hooks.setdefault('PermissionRequest', [])

# Avoid duplicates
for existing in pr_hooks:
    if existing.get('command') == entry['command']:
        print('Hook already installed.')
        sys.exit(0)

pr_hooks.append(entry)

with open(sys.argv[3], 'w') as f:
    json.dump(settings, f, indent=2)
    f.write('\n')

print('Hook installed successfully.')
" "$SETTINGS" "$HOOK_ENTRY" "$SETTINGS_FILE"

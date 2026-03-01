#!/usr/bin/env bash
# Merges VibeCode hooks into ~/.claude/settings.json
#   - PermissionRequest → permission-hook.py
#   - SubagentStart     → subagent-tracker.py
set -euo pipefail

SETTINGS_FILE="$HOME/.claude/settings.json"
HOOKS_DIR="$(cd "$(dirname "$0")" && pwd)"

PERMISSION_HOOK="$HOOKS_DIR/permission-hook.py"
SUBAGENT_HOOK="$HOOKS_DIR/subagent-tracker.py"

for f in "$PERMISSION_HOOK" "$SUBAGENT_HOOK"; do
  if [ ! -f "$f" ]; then
    echo "ERROR: cannot find $f" >&2
    exit 1
  fi
done

mkdir -p "$(dirname "$SETTINGS_FILE")"

# Start from existing settings or empty object
if [ -f "$SETTINGS_FILE" ]; then
  SETTINGS=$(cat "$SETTINGS_FILE")
else
  SETTINGS='{}'
fi

# Use python3 (stdlib) to merge — avoids jq dependency
python3 -c "
import json, sys

settings = json.loads(sys.argv[1])
hooks_to_install = json.loads(sys.argv[2])

hooks = settings.setdefault('hooks', {})

for event_name, command in hooks_to_install:
    event_hooks = hooks.setdefault(event_name, [])
    entry = {'type': 'command', 'command': command}

    # Avoid duplicates
    already = False
    for existing in event_hooks:
        if existing.get('command') == command:
            already = True
            break

    if already:
        print(f'{event_name} hook already installed.')
    else:
        event_hooks.append(entry)
        print(f'{event_name} hook installed.')

with open(sys.argv[3], 'w') as f:
    json.dump(settings, f, indent=2)
    f.write('\n')
" "$SETTINGS" "[
  [\"PermissionRequest\", \"python3 $PERMISSION_HOOK\"],
  [\"SubagentStart\", \"python3 $SUBAGENT_HOOK\"]
]" "$SETTINGS_FILE"

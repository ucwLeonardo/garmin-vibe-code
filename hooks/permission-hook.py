#!/usr/bin/env python3
"""Claude Code PermissionRequest hook — forwards prompts to the Garmin bridge.

Uses only Python stdlib. On bridge failure, exits 1 so Claude Code falls back
to the normal terminal prompt.
"""

import json
import os
import sys
import uuid
import urllib.request
import urllib.error

BRIDGE_URL = os.environ.get("VIBE_CODE_BRIDGE_URL", "http://127.0.0.1:8765")
AUTH_TOKEN = os.environ.get("VIBE_CODE_TOKEN", "")
# Total timeout: a bit longer than the bridge's own PROMPT_TIMEOUT (540s)
REQUEST_TIMEOUT = int(os.environ.get("VIBE_CODE_HOOK_TIMEOUT", "570"))


def summarise(hook_input: dict) -> tuple[str, str]:
    """Extract a tool name and a short human-readable summary."""
    tool_name = hook_input.get("toolName", "unknown")
    tool_input = hook_input.get("toolInput", {})

    if tool_name == "Bash":
        cmd = tool_input.get("command", "")
        summary = cmd[:200]
    elif tool_name == "Edit":
        fp = tool_input.get("file_path", "?")
        old = (tool_input.get("old_string", "") or "")[:60]
        summary = f"{fp}\n{old} → …"
    elif tool_name == "Write":
        fp = tool_input.get("file_path", "?")
        summary = f"Write {fp}"
    elif tool_name == "Read":
        fp = tool_input.get("file_path", "?")
        summary = f"Read {fp}"
    elif tool_name == "Glob":
        summary = tool_input.get("pattern", "?")
    elif tool_name == "Grep":
        summary = tool_input.get("pattern", "?")
    elif tool_name == "NotebookEdit":
        fp = tool_input.get("notebook_path", "?")
        summary = f"Notebook {fp}"
    else:
        summary = json.dumps(tool_input, ensure_ascii=False)[:200]

    return tool_name, summary


def main() -> None:
    raw = sys.stdin.read()
    try:
        hook_input = json.loads(raw)
    except json.JSONDecodeError:
        print("hook: failed to parse stdin JSON", file=sys.stderr)
        sys.exit(1)

    tool_name, summary = summarise(hook_input)
    prompt_id = str(uuid.uuid4())

    payload = json.dumps({
        "id": prompt_id,
        "tool_name": tool_name,
        "summary": summary,
    }).encode()

    headers = {"Content-Type": "application/json"}
    if AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {AUTH_TOKEN}"

    req = urllib.request.Request(
        f"{BRIDGE_URL}/api/prompt",
        data=payload,
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            body = json.loads(resp.read())
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        print(f"hook: bridge unreachable ({exc}), falling back to terminal", file=sys.stderr)
        sys.exit(1)

    decision = body.get("decision", "deny")
    if decision not in ("allow", "deny"):
        decision = "deny"

    output = {
        "hookSpecificOutput": {
            "hookEventName": "PermissionRequest",
            "decision": {"behavior": decision},
        }
    }
    print(json.dumps(output))


if __name__ == "__main__":
    main()

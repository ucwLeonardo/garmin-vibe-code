#!/usr/bin/env python3
"""Claude Code PermissionRequest hook — forwards prompts to the Garmin bridge.

Uses only Python stdlib. On bridge failure, exits 1 so Claude Code falls back
to the normal terminal prompt.

Enriches prompts with session identity and detects AskUserQuestion for selection
navigation on the watch.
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
AGENTS_FILE = "/tmp/vibecode-agents.json"


def get_agent_type(session_id: str) -> str:
    """Look up agent type from the shared tracker file."""
    try:
        with open(AGENTS_FILE, "r") as f:
            agents = json.load(f)
        info = agents.get(session_id, {})
        return info.get("agent_type", "main")
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return "main"


def summarise(hook_input: dict) -> tuple[str, str, str, list[str]]:
    """Extract tool name, summary, prompt type, and options."""
    tool_name = hook_input.get("toolName", "unknown")
    tool_input = hook_input.get("toolInput", {})
    prompt_type = "permission"
    options = []

    if tool_name == "AskUserQuestion":
        prompt_type = "selection"
        questions = tool_input.get("questions", [])
        if questions:
            q = questions[0]
            summary = q.get("question", "Select an option")
            options = [opt.get("label", "?") for opt in q.get("options", [])]
        else:
            summary = "Selection prompt"
    elif tool_name == "Bash":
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

    return tool_name, summary, prompt_type, options


def main() -> None:
    raw = sys.stdin.read()
    try:
        hook_input = json.loads(raw)
    except json.JSONDecodeError:
        print("hook: failed to parse stdin JSON", file=sys.stderr)
        sys.exit(1)

    tool_name, summary, prompt_type, options = summarise(hook_input)
    prompt_id = str(uuid.uuid4())

    # Extract session identity
    session_id = hook_input.get("session_id", "")
    session_name = os.environ.get("VIBE_CODE_SESSION_NAME", session_id[:6] if session_id else "unknown")
    agent_type = get_agent_type(session_id)

    payload = json.dumps({
        "id": prompt_id,
        "tool_name": tool_name,
        "summary": summary,
        "session_name": session_name,
        "agent_type": agent_type,
        "prompt_type": prompt_type,
        "options": options,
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

    selected_option = body.get("selected_option")

    # For selection prompts with a chosen option, return updatedInput
    if decision == "allow" and selected_option and prompt_type == "selection":
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {
                    "behavior": "allow",
                    "updatedInput": selected_option,
                },
            }
        }
    else:
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {"behavior": decision},
            }
        }
    print(json.dumps(output))


if __name__ == "__main__":
    main()

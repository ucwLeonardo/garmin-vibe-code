#!/usr/bin/env python3
"""Claude Code SubagentStart hook — tracks agent identity in a shared state file.

Writes {session_id: {agent_type, agent_name}} to /tmp/vibecode-agents.json
so that the PermissionRequest hook can identify which agent is requesting permission.
Uses only Python stdlib.
"""

import fcntl
import json
import os
import sys

AGENTS_FILE = "/tmp/vibecode-agents.json"


def main() -> None:
    raw = sys.stdin.read()
    try:
        hook_input = json.loads(raw)
    except json.JSONDecodeError:
        print("subagent-tracker: failed to parse stdin JSON", file=sys.stderr)
        sys.exit(0)  # Don't block on parse failure

    session_id = hook_input.get("session_id", "")
    agent_type = hook_input.get("agent_type", "subagent")
    agent_name = hook_input.get("agent_name", "")

    if not session_id:
        sys.exit(0)

    # Read existing state with file locking
    agents = {}
    try:
        with open(AGENTS_FILE, "r") as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            agents = json.load(f)
            fcntl.flock(f, fcntl.LOCK_UN)
    except (FileNotFoundError, json.JSONDecodeError):
        pass

    # Update with new agent info
    agents[session_id] = {
        "agent_type": agent_type,
        "agent_name": agent_name,
    }

    # Write back with exclusive lock
    try:
        with open(AGENTS_FILE, "w") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(agents, f, indent=2)
            f.write("\n")
            fcntl.flock(f, fcntl.LOCK_UN)
    except OSError as exc:
        print(f"subagent-tracker: failed to write {AGENTS_FILE}: {exc}", file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()

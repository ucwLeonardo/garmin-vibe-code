#!/usr/bin/env python3
"""Terminal-based watch simulator — polls the bridge and lets you approve/deny.

Uses only Python stdlib. Run alongside the bridge server for testing without
Garmin hardware.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

BRIDGE_URL = os.environ.get("VIBE_CODE_BRIDGE_URL", "http://127.0.0.1:8765")
AUTH_TOKEN = os.environ.get("VIBE_CODE_TOKEN", "")
POLL_INTERVAL = 2  # seconds


def _headers() -> dict:
    h = {"Content-Type": "application/json"}
    if AUTH_TOKEN:
        h["Authorization"] = f"Bearer {AUTH_TOKEN}"
    return h


def poll_pending() -> dict | None:
    req = urllib.request.Request(
        f"{BRIDGE_URL}/api/pending",
        headers=_headers(),
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = json.loads(resp.read())
    except (urllib.error.URLError, OSError):
        return None

    if body.get("pending"):
        return body
    return None


def send_response(prompt_id: str, decision: str) -> bool:
    payload = json.dumps({"id": prompt_id, "decision": decision}).encode()
    req = urllib.request.Request(
        f"{BRIDGE_URL}/api/respond",
        data=payload,
        headers=_headers(),
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False


def draw_prompt(data: dict) -> None:
    tool = data.get("tool_name", "?")
    summary = data.get("summary", "")
    pid = data.get("id", "?")[:8]
    width = max(40, min(78, max(len(tool) + 4, *(len(l) + 4 for l in summary.splitlines())) if summary else 40))
    border = "+" + "-" * (width - 2) + "+"

    print()
    print(border)
    print(f"| {'PERMISSION REQUEST':^{width - 4}} |")
    print(border)
    print(f"| {'Tool: ' + tool:<{width - 4}} |")
    print(f"| {'ID:   ' + pid:<{width - 4}} |")
    print(border)
    for line in summary.splitlines():
        while len(line) > width - 4:
            print(f"| {line[:width - 4]} |")
            line = line[width - 4:]
        print(f"| {line:<{width - 4}} |")
    print(border)
    print(f"| {'[A]pprove   [D]eny':^{width - 4}} |")
    print(border)


def main() -> None:
    print("=== Garmin VibeCode Watch Simulator ===")
    print(f"Bridge: {BRIDGE_URL}")
    print(f"Auth:   {'set' if AUTH_TOKEN else 'none'}")
    print("Polling for prompts... (Ctrl+C to quit)\n")

    try:
        while True:
            data = poll_pending()
            if data is None:
                sys.stdout.write(".")
                sys.stdout.flush()
                time.sleep(POLL_INTERVAL)
                continue

            draw_prompt(data)
            prompt_id = data["id"]

            while True:
                choice = input("> ").strip().lower()
                if choice in ("a", "approve"):
                    decision = "allow"
                    break
                elif choice in ("d", "deny"):
                    decision = "deny"
                    break
                else:
                    print("Enter [A]pprove or [D]eny")

            ok = send_response(prompt_id, decision)
            status = "sent" if ok else "FAILED"
            print(f"→ {decision.upper()} ({status})\n")

    except KeyboardInterrupt:
        print("\nSimulator stopped.")


if __name__ == "__main__":
    main()

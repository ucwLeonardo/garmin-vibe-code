#!/usr/bin/env python3
"""Terminal-based watch simulator — polls the bridge and lets you approve/deny
or navigate selection prompts.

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


def poll_pending() -> list[dict] | None:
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
        return body.get("queue", [])
    return None


def send_response(prompt_id: str, decision: str, selected_option: str | None = None) -> bool:
    payload_dict: dict = {"id": prompt_id, "decision": decision}
    if selected_option:
        payload_dict["selected_option"] = selected_option
    payload = json.dumps(payload_dict).encode()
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


def send_keystroke(action: str) -> bool:
    payload = json.dumps({"action": action}).encode()
    req = urllib.request.Request(
        f"{BRIDGE_URL}/api/keystroke",
        data=payload,
        headers=_headers(),
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False


def draw_prompt(data: dict, index: int, total: int) -> None:
    tool = data.get("tool_name", "?")
    summary = data.get("summary", "")
    pid = data.get("id", "?")[:8]
    session = data.get("session_name", "?")
    agent = data.get("agent_type", "?")
    prompt_type = data.get("prompt_type", "permission")
    options = data.get("options", [])

    width = max(44, min(78, max(
        len(tool) + 4,
        len(f"[{session}:{agent}]") + 10,
        *(len(l) + 4 for l in summary.splitlines())
    ) if summary else 44))
    border = "+" + "-" * (width - 2) + "+"

    print()
    print(border)

    # Header with session:agent and queue position
    header = f"[{session}:{agent}]"
    if total > 1:
        header += f" {index + 1}/{total}"
    title = "PERMISSION REQUEST" if prompt_type == "permission" else "SELECTION"
    print(f"| {header:<{width - 4}} |")
    print(f"| {title:^{width - 4}} |")
    print(border)
    print(f"| {'Tool: ' + tool:<{width - 4}} |")
    print(f"| {'ID:   ' + pid:<{width - 4}} |")
    print(border)

    for line in summary.splitlines():
        while len(line) > width - 4:
            print(f"| {line[:width - 4]} |")
            line = line[width - 4:]
        print(f"| {line:<{width - 4}} |")

    if prompt_type == "selection" and options:
        print(border)
        for i, opt in enumerate(options):
            marker = ">" if i == 0 else " "
            print(f"| {marker} {i + 1}. {opt:<{width - 8}} |")

    print(border)
    if prompt_type == "selection":
        print(f"| {'Enter number to select, [D]eny to cancel':^{width - 4}} |")
    else:
        print(f"| {'[A]pprove   [D]eny':^{width - 4}} |")

    if total > 1:
        print(f"| {'[N]ext prompt in queue':^{width - 4}} |")
    print(border)


def keyboard_mode() -> None:
    """Interactive keyboard mode for tmux keystroke injection."""
    print("\n=== Keyboard Mode (K to exit) ===")
    print("  UP/DOWN arrow keys, ENTER to confirm, ESC to escape")
    print("  Type: u=Up, d=Down, e=Enter, x=Escape, k=Exit keyboard mode\n")
    while True:
        choice = input("kb> ").strip().lower()
        if choice == "k":
            print("Exited keyboard mode.\n")
            return
        action_map = {"u": "up", "d": "down", "e": "enter", "x": "escape"}
        action = action_map.get(choice)
        if action:
            ok = send_keystroke(action)
            status = "sent" if ok else "FAILED"
            print(f"  {action.upper()} ({status})")
        else:
            print("  u=Up, d=Down, e=Enter, x=Escape, k=Exit")


def main() -> None:
    print("=== Garmin VibeCode Watch Simulator ===")
    print(f"Bridge: {BRIDGE_URL}")
    print(f"Auth:   {'set' if AUTH_TOKEN else 'none'}")
    print("Polling for prompts... (Ctrl+C to quit, K for keyboard mode)\n")

    last_first_id = ""

    try:
        while True:
            queue = poll_pending()
            if queue is None or len(queue) == 0:
                sys.stdout.write(".")
                sys.stdout.flush()
                time.sleep(POLL_INTERVAL)
                continue

            # Show the first prompt (or cycle)
            current_index = 0
            first_id = queue[0].get("id", "")

            if first_id != last_first_id:
                last_first_id = first_id
                print()  # New line after dots

            while True:
                prompt = queue[current_index]
                draw_prompt(prompt, current_index, len(queue))

                prompt_id = prompt["id"]
                prompt_type = prompt.get("prompt_type", "permission")
                options = prompt.get("options", [])

                # Check for navigation commands first
                if len(queue) > 1:
                    print("(Enter [N] to cycle queue, or respond to this prompt)")

                choice = input("> ").strip().lower()

                if choice == "n" and len(queue) > 1:
                    current_index = (current_index + 1) % len(queue)
                    continue
                elif choice == "k":
                    keyboard_mode()
                    break

                # Handle based on prompt type
                if prompt_type == "selection" and options:
                    if choice in ("d", "deny", "c", "cancel"):
                        ok = send_response(prompt_id, "deny")
                        status = "sent" if ok else "FAILED"
                        print(f"  CANCELLED ({status})\n")
                        break
                    try:
                        idx = int(choice) - 1
                        if 0 <= idx < len(options):
                            selected = options[idx]
                            ok = send_response(prompt_id, "allow", selected)
                            status = "sent" if ok else "FAILED"
                            print(f"  SELECTED: {selected} ({status})\n")
                            break
                    except ValueError:
                        pass
                    print(f"Enter 1-{len(options)} to select, or [D]eny to cancel")
                else:
                    if choice in ("a", "approve"):
                        ok = send_response(prompt_id, "allow")
                        status = "sent" if ok else "FAILED"
                        print(f"  APPROVED ({status})\n")
                        break
                    elif choice in ("d", "deny"):
                        ok = send_response(prompt_id, "deny")
                        status = "sent" if ok else "FAILED"
                        print(f"  DENIED ({status})\n")
                        break
                    else:
                        print("Enter [A]pprove, [D]eny, [N]ext, or [K]eyboard mode")

    except KeyboardInterrupt:
        print("\nSimulator stopped.")


if __name__ == "__main__":
    main()

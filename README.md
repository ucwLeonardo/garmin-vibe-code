# Garmin VibeCode

Use your Garmin Descent G1 as a physical hardware remote for Claude Code. When Claude Code needs permission to run a tool, your watch vibrates, shows the request, and you approve or deny from your wrist.

Supports multiple concurrent sessions, selection prompt navigation, and tmux keystroke injection for full remote control.

## Architecture

```
Claude Code (WSL2) ─── Session 1 ("frontend")
    │ PermissionRequest hook         ┌─────────────────────┐
    v                                │                     │
permission-hook.py ──POST──> Bridge Server (port 8765)     │
                             (prompt queue)                 │
Claude Code (WSL2) ─── Session 2 ("backend")          ──ngrok──> Watch App
    │ PermissionRequest hook         │                     │
    v                                │  /api/keystroke     │
permission-hook.py ──POST──> Bridge ─┤  (tmux injection)   │
                                     └─────────────────────┘
                              Hook returns decision <── /api/respond
```

## Prerequisites

- Python 3.10+ (in WSL2)
- Claude Code CLI
- [ngrok](https://ngrok.com/) for HTTPS tunnel (watch requires HTTPS)
- Garmin Connect IQ SDK (for building the watch app)
- Garmin Descent G1 or G1 Solar
- tmux (optional, for keystroke injection)

## Quick Start

### 1. Setup

```bash
cd ~/project/garmin-vibe-code
bash scripts/setup.sh
```

This generates an auth token, installs Python dependencies, and registers both Claude Code hooks (PermissionRequest + SubagentStart). Add the printed exports to your `~/.bashrc`:

```bash
export VIBE_CODE_TOKEN="<generated-token>"
export VIBE_CODE_BRIDGE_URL="http://127.0.0.1:8765"
export VIBE_CODE_SESSION_NAME="main"
```

### 2. Start the Bridge

```bash
bash scripts/start-server.sh
```

### 3. Start ngrok Tunnel

In another terminal:

```bash
ngrok http 8765
```

Note the HTTPS URL (e.g., `https://abc123.ngrok-free.app`).

### 4. Test with Simulator

In another terminal:

```bash
python3 simulator/watch_sim.py
```

Now trigger any tool in Claude Code. The simulator shows queued prompts with session/agent identity, selection navigation, and keyboard mode.

### 5. Deploy Watch App

1. Install the [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/)
2. Build: `monkeyc -f watch-app/monkey.jungle -o VibeCode.prg -d descentg1`
3. Deploy to your watch via Garmin Connect Mobile
4. In the watch app settings (via Garmin Connect Mobile), set:
   - **serverUrl**: Your ngrok HTTPS URL
   - **authToken**: Your `VIBE_CODE_TOKEN` value

For detailed WSL2 setup instructions, see [docs/WSL2-SETUP.md](docs/WSL2-SETUP.md).

## Button Mapping (Descent G1)

```
[UP]         top-left        [BACK]    top-right
[MENU]       middle-left
[DOWN]       bottom-left     [SELECT]  bottom-right
```

### Permission Prompts (approve/deny)

| Button | Action |
|--------|--------|
| SELECT | Approve permission request |
| BACK | Deny permission request |
| UP | Scroll text up |
| DOWN | Scroll text down |
| MENU | Cycle to next prompt in queue |

### Selection Prompts (choose an option)

| Button | Action |
|--------|--------|
| SELECT | Confirm highlighted option |
| BACK | Cancel selection |
| UP | Move highlight up |
| DOWN | Move highlight down |
| MENU | Cycle to next prompt in queue |

### Idle Mode (no pending prompts)

| Button | Action |
|--------|--------|
| SELECT | Send Enter to terminal (tmux) |
| UP | Send Up arrow to terminal (tmux) |
| DOWN | Send Down arrow to terminal (tmux) |

## Multi-Session Support

Run multiple Claude Code sessions with distinct names:

```bash
# Terminal 1:
export VIBE_CODE_SESSION_NAME="frontend"
claude

# Terminal 2:
export VIBE_CODE_SESSION_NAME="backend"
claude
```

The watch displays `[frontend:main]` or `[backend:Explore]` so you know which session and agent is asking. Use the MENU button to cycle through queued prompts.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/prompt` | POST | Hook sends permission/selection request (long-poll) |
| `/api/pending` | GET | Watch polls for pending prompt queue |
| `/api/respond` | POST | Watch sends approve/deny/select decision |
| `/api/keystroke` | POST | Watch sends terminal keystroke via tmux |

All endpoints require `Authorization: Bearer <token>` header.

## Failsafe Behavior

- **Bridge unreachable**: Hook exits with code 1, Claude Code falls back to normal terminal prompt
- **Watch unresponsive**: Prompt times out after 540s and auto-denies
- **Queue full**: Bridge returns 429 when queue exceeds 20 items; hook falls back to terminal
- **No disruption**: If anything in the chain fails, Claude Code works normally

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VIBE_CODE_TOKEN` | (none) | Auth token for bridge API |
| `VIBE_CODE_BRIDGE_URL` | `http://127.0.0.1:8765` | Bridge URL for hook/simulator |
| `VIBE_CODE_HOST` | `0.0.0.0` | Bridge listen address |
| `VIBE_CODE_PORT` | `8765` | Bridge listen port |
| `VIBE_CODE_TIMEOUT` | `540` | Prompt timeout in seconds |
| `VIBE_CODE_MAX_QUEUE` | `20` | Max prompts in queue |
| `VIBE_CODE_TMUX_TARGET` | (none) | tmux target pane (e.g., `claude:0.0`) |
| `VIBE_CODE_SESSION_NAME` | (none) | Session name displayed on watch |

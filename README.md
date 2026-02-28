# Garmin VibeCode

Use your Garmin Descent G1 as a physical hardware remote for Claude Code. When Claude Code needs permission to run a tool, your watch vibrates, shows the request, and you approve or deny from your wrist.

## Architecture

```
Claude Code (WSL2)
    │ PermissionRequest hook
    v
permission-hook.py ──POST──> Bridge Server (port 8765) ──ngrok──> Watch App
                                                                     │
                              Hook returns decision <── /api/respond ─┘
```

## Prerequisites

- Python 3.10+ (in WSL2)
- Claude Code CLI
- [ngrok](https://ngrok.com/) for HTTPS tunnel (watch requires HTTPS)
- Garmin Connect IQ SDK (for building the watch app)
- Garmin Descent G1 or G1 Solar

## Quick Start

### 1. Setup

```bash
cd ~/project/garmin-vibe-code
bash scripts/setup.sh
```

This generates an auth token, installs Python dependencies, and registers the Claude Code hook. Add the printed exports to your `~/.bashrc`:

```bash
export VIBE_CODE_TOKEN="<generated-token>"
export VIBE_CODE_BRIDGE_URL="http://127.0.0.1:8765"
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

Now trigger any tool in Claude Code — the simulator will show the request and let you approve/deny.

### 5. Deploy Watch App

1. Install the [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/)
2. Build: `monkeyc -f watch-app/monkey.jungle -o VibeCode.prg -d descentg1`
3. Deploy to your watch via Garmin Connect Mobile
4. In the watch app settings (via Garmin Connect Mobile), set:
   - **serverUrl**: Your ngrok HTTPS URL
   - **authToken**: Your `VIBE_CODE_TOKEN` value

## Button Mapping (Watch)

| Button | Action |
|--------|--------|
| SELECT | Approve permission request |
| BACK | Deny permission request |
| UP | Scroll up (long prompts) |
| DOWN | Scroll down (long prompts) |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/prompt` | POST | Hook sends permission request (long-poll) |
| `/api/pending` | GET | Watch polls for pending prompts |
| `/api/respond` | POST | Watch sends approve/deny decision |

All endpoints require `Authorization: Bearer <token>` header.

## Failsafe Behavior

- **Bridge unreachable**: Hook exits with code 1, Claude Code falls back to normal terminal prompt
- **Watch unresponsive**: Prompt times out after 540s and auto-denies
- **No disruption**: If anything in the chain fails, Claude Code works normally

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `VIBE_CODE_TOKEN` | (none) | Auth token for bridge API |
| `VIBE_CODE_BRIDGE_URL` | `http://127.0.0.1:8765` | Bridge URL for hook/simulator |
| `VIBE_CODE_HOST` | `0.0.0.0` | Bridge listen address |
| `VIBE_CODE_PORT` | `8765` | Bridge listen port |
| `VIBE_CODE_TIMEOUT` | `540` | Prompt timeout in seconds |

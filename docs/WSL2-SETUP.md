# WSL2 Setup Guide (Win11 + Ubuntu 24.04 + Garmin Descent G1)

Complete setup for using your Garmin Descent G1 as a physical remote for Claude Code running in WSL2.

## Prerequisites

- Windows 11 with WSL2 (Ubuntu 24.04)
- Python 3.10+ (pre-installed on Ubuntu 24.04)
- Node.js 18+ (for Claude Code)
- ngrok account (free tier is fine)
- Garmin Connect Mobile app on your phone
- Garmin Descent G1 paired via Bluetooth to your phone
- Garmin Connect IQ SDK (for building the watch app)

## Step 1: Install Claude Code in WSL2

```bash
npm install -g @anthropic-ai/claude-code
```

## Step 2: Clone and Configure

```bash
git clone <repo-url> ~/project/garmin-vibe-code
cd ~/project/garmin-vibe-code
bash scripts/setup.sh
```

Add the generated exports to your `~/.bashrc`:

```bash
export VIBE_CODE_TOKEN="<generated-token>"
export VIBE_CODE_BRIDGE_URL="http://127.0.0.1:8765"
export VIBE_CODE_SESSION_NAME="main"  # name this terminal
```

## Step 3: Install tmux (for keyboard injection)

tmux allows the watch to send keystrokes to your terminal when Claude Code shows interactive prompts that aren't captured by hooks.

```bash
sudo apt install tmux
```

Start Claude Code inside a tmux session:

```bash
tmux new -s claude
export VIBE_CODE_TMUX_TARGET="claude:0.0"
claude
```

## Step 4: Start the Bridge Server

In a separate tmux pane (or new terminal):

```bash
bash scripts/start-server.sh
```

The bridge listens on port 8765 by default.

## Step 5: Start ngrok Tunnel

The watch requires HTTPS. ngrok provides a free HTTPS tunnel to your local bridge.

```bash
# Install ngrok (one-time):
curl -sSL https://ngrok-agent.s3.amazonaws.com/ngrok-v3-stable-linux-amd64.tgz | sudo tar xz -C /usr/local/bin

# Authenticate (one-time):
ngrok config add-authtoken <your-ngrok-token>

# Start tunnel:
ngrok http 8765
```

Note the HTTPS forwarding URL (e.g., `https://abc123.ngrok-free.app`). You'll need this for the watch app settings.

## Step 6: Test with the Simulator

```bash
python3 simulator/watch_sim.py
```

In another terminal, run `claude` and trigger a tool. The simulator will show the prompt with session/agent identity and let you approve, deny, or navigate selections.

## Step 7: Build the Watch App

### Option A: Build on Windows (recommended)

1. Install the [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/) on Windows
2. Access WSL2 files at `\\wsl$\Ubuntu-24.04\home\<user>\project\garmin-vibe-code`
3. Build:

```cmd
monkeyc -f \\wsl$\Ubuntu-24.04\home\<user>\project\garmin-vibe-code\watch-app\monkey.jungle -o VibeCode.prg -d descentg1
```

### Option B: Build on WSL2

1. Download the [Connect IQ SDK for Linux](https://developer.garmin.com/connect-iq/sdk/)
2. Extract and set `CIQ_HOME`:

```bash
export CIQ_HOME=~/connectiq-sdk
export PATH="$CIQ_HOME/bin:$PATH"
```

3. Build:

```bash
monkeyc -f watch-app/monkey.jungle -o VibeCode.prg -d descentg1
```

## Step 8: Deploy to Garmin Descent G1

1. Connect your Descent G1 to Garmin Connect Mobile (phone)
2. Use the Connect IQ app to sideload `VibeCode.prg`
3. In the watch app settings (via Garmin Connect Mobile), configure:
   - **serverUrl**: Your ngrok HTTPS URL (e.g., `https://abc123.ngrok-free.app`)
   - **authToken**: Your `VIBE_CODE_TOKEN` value

## Step 9: Multi-Session Setup

Run multiple Claude Code sessions, each identified on the watch:

```bash
# Terminal 1:
export VIBE_CODE_SESSION_NAME="frontend"
tmux new -s frontend
claude

# Terminal 2:
export VIBE_CODE_SESSION_NAME="backend"
tmux new -s backend
claude
```

Each session's prompts display as `[frontend:main]` or `[backend:main]` on the watch. When agents spawn, the agent type is shown too (e.g., `[frontend:Explore]`).

Use the MENU button on the watch to cycle through queued prompts from different sessions.

## Troubleshooting

### WSL2 clock skew

If you see TLS errors with ngrok or weird certificate issues:

```bash
sudo hwclock -s
```

### Bridge unreachable

- Verify the bridge is running: `curl http://127.0.0.1:8765/api/health`
- Check `VIBE_CODE_BRIDGE_URL` is set correctly
- Ensure port 8765 is not blocked by a firewall

### ngrok reconnection

Free-tier ngrok URLs change on restart. After restarting ngrok:

1. Note the new HTTPS URL
2. Update the watch app's `serverUrl` setting in Garmin Connect Mobile

### Watch shows no connection

- Verify your phone has internet access
- Check Bluetooth connection between watch and phone
- Ensure the watch app has the correct `serverUrl` and `authToken`
- Try force-closing and reopening the watch app

### Permission hook not firing

- Verify the hook is installed: check `~/.claude/settings.json` for the `PermissionRequest` entry
- Re-run `bash hooks/install-hooks.sh` if needed
- Check hook logs: `VIBE_CODE_BRIDGE_URL` and `VIBE_CODE_TOKEN` must be set in the shell where Claude Code runs

### tmux keystroke injection not working

- Verify tmux is running: `tmux ls`
- Check the target: `VIBE_CODE_TMUX_TARGET` must match your session (e.g., `claude:0.0`)
- Test manually: `tmux send-keys -t claude:0.0 Enter`

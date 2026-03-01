import os

HOST = os.environ.get("VIBE_CODE_HOST", "0.0.0.0")
PORT = int(os.environ.get("VIBE_CODE_PORT", "8765"))
AUTH_TOKEN = os.environ.get("VIBE_CODE_TOKEN", "")
PROMPT_TIMEOUT = int(os.environ.get("VIBE_CODE_TIMEOUT", "540"))
MAX_QUEUE_SIZE = int(os.environ.get("VIBE_CODE_MAX_QUEUE", "20"))
TMUX_TARGET = os.environ.get("VIBE_CODE_TMUX_TARGET", "")

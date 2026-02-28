import os

HOST = os.environ.get("VIBE_CODE_HOST", "0.0.0.0")
PORT = int(os.environ.get("VIBE_CODE_PORT", "8765"))
AUTH_TOKEN = os.environ.get("VIBE_CODE_TOKEN", "")
PROMPT_TIMEOUT = int(os.environ.get("VIBE_CODE_TIMEOUT", "540"))

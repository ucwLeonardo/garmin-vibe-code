"""Bridge server: relays permission prompts from Claude Code hooks to the Garmin watch.

Supports multiple concurrent prompts via an ordered queue. Each prompt has its own
asyncio.Event so multiple hooks can long-poll simultaneously.
"""

import asyncio
import logging
import time
from collections import OrderedDict

from aiohttp import web

from config import HOST, PORT, AUTH_TOKEN, PROMPT_TIMEOUT, MAX_QUEUE_SIZE, TMUX_TARGET

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bridge")

# ── Shared state ─────────────────────────────────────────────────────────────
prompt_queue: OrderedDict[str, dict] = OrderedDict()  # id -> {data, event, decision, ...}


def _check_auth(request: web.Request) -> None:
    if not AUTH_TOKEN:
        return
    header = request.headers.get("Authorization", "")
    if header != f"Bearer {AUTH_TOKEN}":
        raise web.HTTPUnauthorized(text="invalid or missing auth token")


# ── Endpoints ────────────────────────────────────────────────────────────────
async def health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})


async def post_prompt(request: web.Request) -> web.Response:
    """Hook script POSTs here and blocks until the watch user responds."""
    _check_auth(request)

    body = await request.json()
    prompt_id = body.get("id", "")
    tool_name = body.get("tool_name", "unknown")
    summary = body.get("summary", "")
    session_name = body.get("session_name", "")
    agent_type = body.get("agent_type", "main")
    prompt_type = body.get("prompt_type", "permission")
    options = body.get("options", [])

    if len(prompt_queue) >= MAX_QUEUE_SIZE:
        return web.json_response(
            {"error": "prompt queue full"}, status=429
        )

    event = asyncio.Event()
    prompt_queue[prompt_id] = {
        "id": prompt_id,
        "tool_name": tool_name,
        "summary": summary,
        "session_name": session_name,
        "agent_type": agent_type,
        "prompt_type": prompt_type,
        "options": options,
        "created": time.time(),
        "event": event,
        "decision": None,
        "selected_option": None,
    }

    log.info("prompt %s queued  tool=%s session=%s agent=%s type=%s (queue size: %d)",
             prompt_id, tool_name, session_name, agent_type, prompt_type, len(prompt_queue))

    try:
        await asyncio.wait_for(event.wait(), timeout=PROMPT_TIMEOUT)
    except asyncio.TimeoutError:
        log.warning("prompt %s timed out after %ss", prompt_id, PROMPT_TIMEOUT)
        prompt_queue.pop(prompt_id, None)
        return web.json_response({"decision": "deny", "reason": "timeout"})

    entry = prompt_queue.pop(prompt_id, {})
    decision = entry.get("decision", "deny")
    selected_option = entry.get("selected_option")

    log.info("prompt %s resolved  decision=%s selected=%s", prompt_id, decision, selected_option)

    result = {"decision": decision}
    if selected_option:
        result["selected_option"] = selected_option
    return web.json_response(result)


async def get_pending(request: web.Request) -> web.Response:
    """Watch polls this endpoint. Returns the full queue."""
    _check_auth(request)

    if not prompt_queue:
        return web.json_response({"pending": False})

    queue_list = []
    for pid, entry in prompt_queue.items():
        queue_list.append({
            "id": entry["id"],
            "tool_name": entry["tool_name"],
            "summary": entry["summary"],
            "session_name": entry["session_name"],
            "agent_type": entry["agent_type"],
            "prompt_type": entry["prompt_type"],
            "options": entry["options"],
        })

    return web.json_response({
        "pending": True,
        "count": len(queue_list),
        "queue": queue_list,
    })


async def post_respond(request: web.Request) -> web.Response:
    """Watch sends its decision here."""
    _check_auth(request)

    body = await request.json()
    resp_id = body.get("id", "")
    decision = body.get("decision", "deny")
    selected_option = body.get("selected_option")

    entry = prompt_queue.get(resp_id)
    if entry is None:
        return web.json_response({"error": "no matching prompt"}, status=404)

    if decision not in ("allow", "deny"):
        return web.json_response({"error": "decision must be allow or deny"}, status=400)

    entry["decision"] = decision
    entry["selected_option"] = selected_option
    entry["event"].set()

    return web.json_response({"status": "ok"})


async def post_keystroke(request: web.Request) -> web.Response:
    """Send a keystroke to a tmux target pane for terminal navigation."""
    _check_auth(request)

    body = await request.json()
    action = body.get("action", "")

    key_map = {"up": "Up", "down": "Down", "enter": "Enter", "escape": "Escape"}
    key = key_map.get(action)

    if not key:
        return web.json_response({"error": "invalid action"}, status=400)
    if not TMUX_TARGET:
        return web.json_response({"error": "no tmux target configured"}, status=400)

    proc = await asyncio.create_subprocess_exec(
        "tmux", "send-keys", "-t", TMUX_TARGET, key,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await proc.wait()

    return web.json_response({"status": "ok"})


# ── App ──────────────────────────────────────────────────────────────────────
def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/api/health", health)
    app.router.add_post("/api/prompt", post_prompt)
    app.router.add_get("/api/pending", get_pending)
    app.router.add_post("/api/respond", post_respond)
    app.router.add_post("/api/keystroke", post_keystroke)
    return app


if __name__ == "__main__":
    if not AUTH_TOKEN:
        log.warning("VIBE_CODE_TOKEN is not set — running WITHOUT authentication")
    if TMUX_TARGET:
        log.info("tmux keystroke target: %s", TMUX_TARGET)
    log.info("starting bridge on %s:%s  timeout=%ss  max_queue=%d",
             HOST, PORT, PROMPT_TIMEOUT, MAX_QUEUE_SIZE)
    web.run_app(create_app(), host=HOST, port=PORT)

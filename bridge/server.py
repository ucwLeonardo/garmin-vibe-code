"""Bridge server: relays permission prompts from Claude Code hooks to the Garmin watch."""

import asyncio
import logging
import time

from aiohttp import web

from config import HOST, PORT, AUTH_TOKEN, PROMPT_TIMEOUT

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bridge")

# ── Shared state ─────────────────────────────────────────────────────────────
pending_prompt: dict | None = None
prompt_event: asyncio.Event | None = None
prompt_decision: str | None = None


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
    global pending_prompt, prompt_event, prompt_decision
    _check_auth(request)

    body = await request.json()
    prompt_id = body.get("id", "")
    tool_name = body.get("tool_name", "unknown")
    summary = body.get("summary", "")

    if pending_prompt is not None:
        return web.json_response(
            {"error": "another prompt is already pending"}, status=409
        )

    prompt_event = asyncio.Event()
    prompt_decision = None
    pending_prompt = {
        "id": prompt_id,
        "tool_name": tool_name,
        "summary": summary,
        "created": time.time(),
    }

    log.info("prompt %s queued  tool=%s", prompt_id, tool_name)

    try:
        await asyncio.wait_for(prompt_event.wait(), timeout=PROMPT_TIMEOUT)
    except asyncio.TimeoutError:
        log.warning("prompt %s timed out after %ss", prompt_id, PROMPT_TIMEOUT)
        pending_prompt = None
        prompt_event = None
        return web.json_response({"decision": "deny", "reason": "timeout"})

    decision = prompt_decision
    pending_prompt = None
    prompt_event = None
    prompt_decision = None

    log.info("prompt %s resolved  decision=%s", prompt_id, decision)
    return web.json_response({"decision": decision})


async def get_pending(request: web.Request) -> web.Response:
    """Watch polls this endpoint every 2 seconds."""
    _check_auth(request)

    if pending_prompt is None:
        return web.json_response({"pending": False})

    return web.json_response({
        "pending": True,
        "id": pending_prompt["id"],
        "tool_name": pending_prompt["tool_name"],
        "summary": pending_prompt["summary"],
    })


async def post_respond(request: web.Request) -> web.Response:
    """Watch sends its decision here."""
    global prompt_decision
    _check_auth(request)

    body = await request.json()
    resp_id = body.get("id", "")
    decision = body.get("decision", "deny")

    if pending_prompt is None:
        return web.json_response({"error": "no pending prompt"}, status=404)

    if pending_prompt["id"] != resp_id:
        return web.json_response({"error": "prompt id mismatch"}, status=400)

    if decision not in ("allow", "deny"):
        return web.json_response({"error": "decision must be allow or deny"}, status=400)

    prompt_decision = decision
    prompt_event.set()

    return web.json_response({"status": "ok"})


# ── App ──────────────────────────────────────────────────────────────────────
def create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/api/health", health)
    app.router.add_post("/api/prompt", post_prompt)
    app.router.add_get("/api/pending", get_pending)
    app.router.add_post("/api/respond", post_respond)
    return app


if __name__ == "__main__":
    if not AUTH_TOKEN:
        log.warning("VIBE_CODE_TOKEN is not set — running WITHOUT authentication")
    log.info("starting bridge on %s:%s  timeout=%ss", HOST, PORT, PROMPT_TIMEOUT)
    web.run_app(create_app(), host=HOST, port=PORT)

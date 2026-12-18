"""Receives Telegram messages by long polling, so the bot works without a public URL.

Each text message becomes a lead event (or a reply on an existing lead). /start gets a fixed welcome
and creates no lead. Replies to leads go back out through the normal outbox.
"""
from __future__ import annotations

import logging
import threading
import time

import httpx

from app.channels.contacts import PayloadError
from app.channels.telegram import from_telegram
from app.config import get_settings

log = logging.getLogger("leadflow.telegram")
WELCOME = ("Hi! Tell us what you need help with (for example a website or online store), "
           "plus your timeline and budget if you have them, and we'll get back to you.")


def _api(token: str, method: str, **payload) -> dict:
    r = httpx.post(f"https://api.telegram.org/bot{token}/{method}", json=payload, timeout=payload.get("timeout", 0) + 15)
    r.raise_for_status()
    return r.json()


def handle_update(update: dict, token: str, process) -> str:
    """Route one update. Returns what happened, for tests and logs."""
    msg = update.get("message") or {}
    text = (msg.get("text") or "").strip()
    if not text:
        return "ignored"
    if text.split()[0].split("@")[0] == "/start":
        _api(token, "sendMessage", chat_id=msg["chat"]["id"], text=WELCOME)
        return "welcome"
    try:
        lead = from_telegram(update)
    except PayloadError:
        return "ignored"
    process(lead)
    return "lead"


def poll_forever(stop: threading.Event, process=None) -> None:
    token = get_settings().telegram_bot_token
    if process is None:
        from app.api import pipeline
        process = pipeline.handle
    try:
        _api(token, "deleteWebhook")                 # long polling and a webhook cannot both be active
    except httpx.HTTPError as e:
        log.warning("telegram deleteWebhook failed: %s", type(e).__name__)
    offset = None
    while not stop.is_set():
        try:
            data = _api(token, "getUpdates", timeout=25, offset=offset, allowed_updates=["message"])
            for u in data.get("result", []):
                offset = u["update_id"] + 1
                try:
                    handle_update(u, token, process)
                except Exception:                    # one bad update must never stop the bot
                    log.exception("telegram update %s failed", u.get("update_id"))
        except httpx.HTTPError as e:
            log.warning("telegram poll error: %s", type(e).__name__)
            stop.wait(5)
        except Exception:
            log.exception("telegram poller crashed, retrying")
            time.sleep(5)


def start() -> threading.Event | None:
    """Start polling in a background thread when a token is set and delivery is real."""
    s = get_settings()
    if not (s.telegram_bot_token and s.delivery_mode == "real"):
        return None
    stop = threading.Event()
    threading.Thread(target=poll_forever, args=(stop,), name="telegram-poller", daemon=True).start()
    log.info("telegram polling started")
    return stop

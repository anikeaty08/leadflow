"""In-process event bus feeding the live Server-Sent-Events stream (agent graph progress)."""
from __future__ import annotations

import asyncio
import json
import time

_subs: set[asyncio.Queue] = set()
_loop: asyncio.AbstractEventLoop | None = None


def bind_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _loop
    _loop = loop


def subscribe() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=500)
    _subs.add(q)
    return q


def unsubscribe(q: asyncio.Queue) -> None:
    _subs.discard(q)


def publish(kind: str, lead_id: str | None, **data) -> None:
    """Thread-safe: called from graph worker threads."""
    msg = json.dumps({"kind": kind, "lead_id": lead_id, "t": round(time.time(), 3), **data}, default=str)
    if _loop is None:
        return
    for q in list(_subs):
        _loop.call_soon_threadsafe(lambda q=q: q.full() or q.put_nowait(msg))

"""Tiny in-memory sliding-window limiter for the public demo endpoint (protects the OpenAI budget)."""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

PER_IP = (12, 600)         # 12 submissions per 10 minutes per visitor
GLOBAL = (300, 3600)       # 300 per hour across all visitors
_hits: dict[str, deque] = defaultdict(deque)


def _allow(key: str, limit: int, window: int, now: float) -> bool:
    q = _hits[key]
    while q and q[0] <= now - window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


def check(request: Request) -> None:
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
    now = time.time()
    if not (_allow("g", *GLOBAL, now) and _allow(ip, *PER_IP, now)):
        raise HTTPException(429, "Demo limit reached. Please try again in a few minutes.")

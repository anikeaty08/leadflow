"""Handles silence: leads who never answer. Runs as a light background sweep.

- Waiting on a clarifying question past CLARIFY_TIMEOUT_H: resume the graph with "no reply",
  which scores conservatively (the brief's "if the lead does not reply").
- A meeting offer nobody answered past the same window: hand to a person, so a hot lead is not lost.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.config import get_settings
from app.crm.db import session
from app.crm.models import Lead
from app.graph import runner
from app.graph.nodes.actions import _handover
from app.schemas import Status

log = logging.getLogger("leadflow.scheduler")


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def sweep(now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=get_settings().clarify_timeout_h)
    with session() as s:
        rows = [(l.id, l.status, l.clarification or {}, _aware(l.updated_at)) for l in s.scalars(
            select(Lead).where(Lead.status.in_([Status.qualifying.value, Status.follow_up_sent.value])))]
    out = {"scored_without_reply": 0, "offers_escalated": 0}
    for lid, status, clar, updated in rows:
        if updated > cutoff:
            continue
        try:
            if status == Status.qualifying.value and clar.get("asked"):
                if runner.clarification_timeout(lid).get("action") == "done":
                    out["scored_without_reply"] += 1
            elif status == Status.follow_up_sent.value and clar.get("slots") and not clar.get("booked") \
                    and not clar.get("escalated"):
                with session() as s:
                    row = s.get(Lead, lid)
                    row.clarification = {**(row.clarification or {}), "escalated": True}
                _handover(lid, "meeting offer unanswered: a person should follow up", "normal")
                out["offers_escalated"] += 1
        except Exception:
            log.exception("sweep failed for lead %s", lid)
    return out


def start(interval_s: int = 600) -> threading.Event:
    stop = threading.Event()

    def loop():
        while not stop.wait(interval_s):
            try:
                sweep()
            except Exception:
                log.exception("sweep crashed")
    threading.Thread(target=loop, name="scheduler", daemon=True).start()
    return stop

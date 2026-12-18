"""Confirms a meeting once the lead picks one of the offered slots."""
from __future__ import annotations

import re
from datetime import datetime

from app.booking import meet, slots as sl
from app.crm.activity import audit, log_event, push_error, transition
from app.crm.db import session
from app.crm.models import Contact, Lead
from app.delivery import outbox, templates
from app.schemas import Status

PICK = re.compile(r"^\s*(?:option\s*|slot\s*)?([123])\b", re.I)


def parse_choice(text: str) -> int | None:
    m = PICK.match(text or "")
    return int(m.group(1)) if m else None


def confirm(lead_id: str, choice: int) -> dict:
    with session() as s:
        offered = (s.get(Lead, lead_id).clarification or {}).get("slots") or []
    if not 1 <= choice <= len(offered):
        return {"ok": False, "reason": "no such slot"}
    return confirm_at(lead_id, datetime.fromisoformat(offered[choice - 1]), f"slot {choice}")


def confirm_at(lead_id: str, start: datetime, how: str = "requested time") -> dict:
    with session() as s:
        lead = s.get(Lead, lead_id)
        c = s.get(Contact, lead.contact_id)
        name, email = (c.name or "there").split(" ")[0], c.email
    try:
        m = meet.create_meeting(start, email, name)
    except Exception as e:                      # calendar API down: do not lose a hot lead
        push_error(lead_id, "booking", e)
        m = {"link": None, "event_id": None, "mode": "failed"}
    link = f" Join: {m['link']}" if m.get("link") else " A teammate will send the joining link shortly."
    outbox.deliver(lead_id, "hot_confirm", templates.render(
        "hot_confirm", name=name, slot=sl.label(start), link=link), counts=False)
    with session() as s:
        row = s.get(Lead, lead_id)
        row.clarification = {**(row.clarification or {}), "booked": start.isoformat(), "meet": m}
        transition(s, row, Status.meeting_booked, f"{how} confirmed ({m['mode']})")
        log_event(s, lead_id, "meeting_booked", slot=start.isoformat(), mode=m["mode"], link=bool(m.get("link")))
        audit(s, lead_id, "booking_confirm", decision=how, action=m["mode"])
    return {"ok": True, "slot": start.isoformat(), **m}

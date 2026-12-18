"""Replies from a lead who already has a follow-up or meeting offer.

The model (app.llm.reply) reads the reply and calls tools. This module executes those tool calls:
book, re-offer, answer an approved question, opt out, or hand over. Code words every message and
validates every time, so the model can understand anything but cannot promise anything.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select

from app.booking import service as booking, slots as sl, when
from app.crm.activity import audit
from app.crm.db import session
from app.crm.models import Lead, OutboxMessage
from app.delivery import outbox, templates
from app.graph.nodes.actions import _handover, opt_out_agent
from app.graph.nodes.common import first_name, load
from app.guards import guard
from app.knowledge.faq import FAQ
from app.llm import reply
from app.schemas import Status

QUIET = ("abuse", "legal")                       # never answer these: a person decides


def _step(lead_id: str) -> int:
    with session() as s:
        return 1 + s.scalar(select(func.count()).select_from(OutboxMessage).where(OutboxMessage.lead_id == lead_id))


def _say(lead_id: str, template: str, **slots) -> None:
    _, c = load(lead_id)
    outbox.deliver(lead_id, template, templates.render(template, name=first_name(c), **slots),
                   step=_step(lead_id), counts=False)               # replies to what the lead said are not outreach


def _status(lead_id: str) -> str:
    with session() as s:
        return s.get(Lead, lead_id).status


def handle(lead_id: str, text: str, now: datetime | None = None) -> dict | None:
    """Result dict if handled here, or None to let the normal graph run (regex opt-out/sensitive, new enquiry)."""
    with session() as s:
        lead = s.get(Lead, lead_id)
        status, clar = lead.status, dict(lead.clarification or {})
    if status != Status.follow_up_sent.value or clar.get("booked"):
        return None
    g = guard.check(text)
    if g.opt_out or g.sensitive or g.injection:
        return None                                                  # deterministic guards win, always
    offered = [datetime.fromisoformat(x) for x in clar.get("slots") or []]
    calls = reply.decide(text, [sl.label(d) for d in offered], now)
    with session() as s:
        audit(s, lead_id, "converse", input={"text": text}, output={"tool_calls": calls},
              decision=",".join(c["tool"] for c in calls))
    result: dict = {"action": "none", "tools": [c["tool"] for c in calls]}
    # answer questions first, so a reply like "2, and how much is it?" gets both the answer and the booking
    for call in sorted(calls, key=lambda c: c["tool"] != "answer_faq"):
        if _status(lead_id) != Status.follow_up_sent.value:          # already booked / handed over / opted out
            break
        result.update(_run(lead_id, call, offered, now))
    return result


def _run(lead_id: str, call: dict, offered: list[datetime], now: datetime | None) -> dict:
    tool, a = call["tool"], call["args"]

    if tool == "book_slot":
        return {"action": "booked", **booking.confirm(lead_id, a["slot_number"])}

    if tool == "book_time":
        start = datetime.fromisoformat(a["start_iso_ist"])
        if (why := when.check(start, now)) is None:
            return {"action": "booked", **booking.confirm_at(lead_id, start, "time proposed by the lead")}
        fresh = sl.next_slots(3, now)
        with session() as s:
            row = s.get(Lead, lead_id)
            row.clarification = {**(row.clarification or {}), "slots": [d.isoformat() for d in fresh]}
            audit(s, lead_id, "converse", decision=f"proposed time rejected: {why}", action="re-offered slots")
        _say(lead_id, "hot_time_retry", slots="\n".join(f"{i}) {sl.label(d)}" for i, d in enumerate(fresh, 1)))
        return {"action": "re_offered", "reason": why}

    if tool == "answer_faq" and a["faq_id"] in FAQ:
        nxt = "When you're ready, reply with 1, 2 or 3 to pick a time." if offered else \
              "If you'd like to talk it through, reply with a day and time on a weekday."
        _say(lead_id, "faq_answer", answer=FAQ[a["faq_id"]][1], next=nxt)
        return {"action": "answered", "faq": a["faq_id"]}

    if tool == "decline":
        _handover(lead_id, "lead declined or deferred the meeting")
        return {"action": "handover", "route": "human_review"}

    if tool == "stop_contacting":
        opt_out_agent({"lead_id": lead_id})
        return {"action": "opted_out", "route": "opted_out"}

    kind = a.get("kind", "other")                                    # hand_to_human (and anything unrecognised)
    _handover(lead_id, f"lead reply needs a person ({kind})", "urgent" if kind in ("legal", "abuse", "complaint") else "normal")
    if kind not in QUIET:
        _say(lead_id, "handover_ack")
    return {"action": "handover", "route": "human_review"}

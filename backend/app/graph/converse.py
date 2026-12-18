"""Replies from a lead who already has a follow-up or meeting offer: book, re-offer, answer, or hand over.

The model reads the reply (app.llm.reply); every outcome below is decided and worded by code.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select

from app.booking import service as booking, slots as sl, when
from app.crm.activity import audit
from app.crm.db import session
from app.crm.models import Lead, OutboxMessage
from app.delivery import outbox, templates
from app.graph.nodes.actions import _handover
from app.graph.nodes.common import first_name, load
from app.guards import guard
from app.knowledge.faq import FAQ
from app.llm import reply
from app.schemas import Status


def _step(lead_id: str) -> int:
    with session() as s:
        return 1 + s.scalar(select(func.count()).select_from(OutboxMessage).where(OutboxMessage.lead_id == lead_id))


def _say(lead_id: str, template: str, **slots) -> None:
    _, c = load(lead_id)
    outbox.deliver(lead_id, template, templates.render(template, name=first_name(c), **slots),
                   step=_step(lead_id), counts=False)               # replies to what the lead said are not outreach


def handle(lead_id: str, text: str, now: datetime | None = None) -> dict | None:
    """Returns a result dict if handled here, or None to let the normal graph run (opt-out, sensitive, new enquiry)."""
    with session() as s:
        lead = s.get(Lead, lead_id)
        status, clar = lead.status, dict(lead.clarification or {})
    if status != Status.follow_up_sent.value or clar.get("booked"):
        return None
    g = guard.check(text)
    if g.opt_out or g.sensitive or g.injection:
        return None
    offered = [datetime.fromisoformat(x) for x in clar.get("slots") or []]
    r = reply.interpret(text, [sl.label(d) for d in offered], now)
    with session() as s:
        audit(s, lead_id, "converse", input={"text": text}, output=r.model_dump(), decision=r.intent,
              model=None, prompt_version=None)

    if r.intent == "pick_slot" and r.slot_number and offered:
        return {"action": "booked", **booking.confirm(lead_id, r.slot_number)}

    if r.intent == "propose_time" and r.proposed_start_ist:
        start = datetime.fromisoformat(r.proposed_start_ist)
        if (why := when.check(start, now)) is None:
            return {"action": "booked", **booking.confirm_at(lead_id, start, "time proposed by the lead")}
        fresh = sl.next_slots(3, now)
        with session() as s:
            row = s.get(Lead, lead_id)
            row.clarification = {**(row.clarification or {}), "slots": [d.isoformat() for d in fresh]}
            audit(s, lead_id, "converse", decision=f"proposed time rejected: {why}", action="re-offered slots")
        _say(lead_id, "hot_time_retry", slots="\n".join(f"{i}) {sl.label(d)}" for i, d in enumerate(fresh, 1)))
        return {"action": "re_offered", "reason": why}

    if r.intent == "faq" and r.faq_id in FAQ:
        nxt = "When you're ready, reply with 1, 2 or 3 to pick a time." if offered else \
              "If you'd like to talk it through, reply with a day and time on a weekday."
        _say(lead_id, "faq_answer", answer=FAQ[r.faq_id][1], next=nxt)
        return {"action": "answered", "faq": r.faq_id}

    if r.intent == "decline":
        _handover(lead_id, "lead declined or deferred the meeting")
        return {"action": "handover", "route": "human_review"}

    _handover(lead_id, "lead replied with something the agent should not answer on its own")
    _say(lead_id, "handover_ack")
    return {"action": "handover", "route": "human_review"}

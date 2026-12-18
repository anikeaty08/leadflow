"""Action agents: booking, follow-up, nurture/park, handover, opt-out."""
from app.booking import slots as sl
from types import SimpleNamespace

from app.crm.activity import audit, log_event, transition
from app.crm.db import session
from app.crm.models import Contact, HumanReview, Lead
from app.delivery import outbox, templates
from app.delivery.senders import pick_channel
from app.graph.nodes.common import first_name, load
from app.schemas import Extraction, Status


def _need(state) -> str:
    return (state.get("extraction") or {}).get("need") or "your project"


def _handover(lid: str, reason: str, priority: str = "normal"):
    with session() as s:
        s.add(HumanReview(lead_id=lid, reason=reason[:200], priority=priority))
        row = s.get(Lead, lid)
        row.owner, row.route = "human", "human_review"
        transition(s, row, Status.handed_over, reason)
        audit(s, lid, "handover", decision=reason, action=f"priority={priority}")


def _unreachable(c: dict) -> bool:
    """No channel we can message (e.g. phone number only): a person should call instead of us retrying."""
    return pick_channel(SimpleNamespace(**c)) == "none"


def booking_agent(state):
    lid = state["lead_id"]
    _, c = load(lid)
    if _unreachable(c):
        _handover(lid, "hot lead is phone-only (no messaging channel): call them", "urgent")
        return {"route": "human_review", "trail": ["book:no_channel->handover"]}
    slots = sl.next_slots(3)
    lines = "\n".join(f"{i}) {sl.label(d)}" for i, d in enumerate(slots, 1))
    res = outbox.deliver(lid, "hot_offer_slots", templates.render(
        "hot_offer_slots", name=first_name(c), need=_need(state)[:60], slots=lines))
    if res in ("failed", "blocked_limit"):
        _handover(lid, f"hot lead: could not reach automatically ({res})", "urgent")
        return {"route": "human_review", "trail": [f"book:{res}->handover"]}
    with session() as s:
        row = s.get(Lead, lid)
        row.clarification = {**(row.clarification or {}), "slots": [d.isoformat() for d in slots]}
        transition(s, row, Status.follow_up_sent, "meeting slots offered")
        audit(s, lid, "booking_agent", decision=res, action="offered 3 slots")
    return {"trail": ["book:slots_offered"]}


def followup_agent(state):
    lid = state["lead_id"]
    _, c = load(lid)
    if _unreachable(c):
        _handover(lid, "warm lead is phone-only (no messaging channel): call them")
        return {"route": "human_review", "trail": ["followup:no_channel->handover"]}
    res = outbox.deliver(lid, "warm_followup", templates.render("warm_followup", name=first_name(c), need=_need(state)[:60]))
    if res == "failed":
        _handover(lid, "warm follow-up delivery failed")
        return {"route": "human_review", "trail": ["followup:failed->handover"]}
    with session() as s:
        row = s.get(Lead, lid)
        if res == "sent":
            transition(s, row, Status.follow_up_sent, "warm follow-up sent")
        audit(s, lid, "followup_agent", decision=res, action="warm_followup")
    return {"trail": [f"followup:{res}"]}


def nurture_agent(state):
    lid = state["lead_id"]
    _, c = load(lid)
    route = state["route"]
    res = "parked"
    if route == "nurture":
        res = outbox.deliver(lid, "cold_nurture", templates.render("cold_nurture", name=first_name(c)))
    with session() as s:
        row = s.get(Lead, lid)
        transition(s, row, Status.nurture if route == "nurture" else Status.closed, f"cold: {route}")
        audit(s, lid, "nurture_agent", decision=route, action=res)
    return {"trail": [f"{route}:{res}"]}


def handover_agent(state):
    lid = state["lead_id"]
    reason = state.get("human_reason") or "needs review"
    urgent = reason.startswith("sensitive")
    _handover(lid, reason, "urgent" if urgent else "normal")
    kind = (state.get("guard") or {}).get("sensitive_kind")
    _, c = load(lid)
    if kind not in ("abuse", "legal") and not _unreachable(c):   # never answer abuse/legal threats; skip unreachable contacts
        outbox.deliver(lid, "handover_ack", templates.render("handover_ack", name=first_name(c)))
    return {"route": "human_review", "trail": ["handover"]}


def opt_out_agent(state):
    lid = state["lead_id"]
    _, c = load(lid)
    outbox.deliver(lid, "opt_out_ack", templates.render("opt_out_ack"), counts=False)   # last message ever
    with session() as s:
        s.get(Contact, c["id"]).opted_out = True
        row = s.get(Lead, lid)
        transition(s, row, Status.opted_out, "lead asked to stop")
        row.owner, row.route = "none", "opted_out"
        audit(s, lid, "opt_out", decision="opted_out", action="ack sent, automation disabled")
    return {"route": "opted_out", "trail": ["opt_out"]}

"""Action agents: booking, follow-up, nurture/park, handover, opt-out."""
from app.booking import slots as sl
from app.crm.activity import audit, log_event, transition
from app.crm.db import session
from app.crm.models import Contact, HumanReview, Lead
from app.delivery import outbox, templates
from app.graph.nodes.common import first_name, load
from app.schemas import Extraction, Status


def _need(state) -> str:
    return (state.get("extraction") or {}).get("need") or "your project"


def _handover(lid: str, reason: str, priority: str = "normal"):
    with session() as s:
        s.add(HumanReview(lead_id=lid, reason=reason[:200], priority=priority))
        row = s.get(Lead, lid)
        row.owner = "human"
        transition(s, row, Status.handed_over, reason)
        audit(s, lid, "handover", decision=reason, action=f"priority={priority}")


def booking_agent(state):
    lid = state["lead_id"]
    _, c = load(lid)
    slots = sl.next_slots(3)
    lines = "\n".join(f"{i}) {sl.label(d)}" for i, d in enumerate(slots, 1))
    res = outbox.deliver(lid, "hot_offer_slots", templates.render(
        "hot_offer_slots", name=first_name(c), need=_need(state)[:60], slots=lines))
    if res in ("failed", "blocked_limit") or not (c["email"] or c["telegram_chat_id"] or c["instagram_handle"]):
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
    if kind not in ("abuse", "legal"):                     # never trade words with abuse / legal threats
        _, c = load(lid)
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
        row.owner = "none"
        audit(s, lid, "opt_out", decision="opted_out", action="ack sent, automation disabled")
    return {"route": "opted_out", "trail": ["opt_out"]}

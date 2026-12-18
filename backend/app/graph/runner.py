"""Entry points the API calls: start, resume or short-circuit the graph for a lead."""
from __future__ import annotations

from langgraph.types import Command

from app.booking import service as booking
from app.crm.activity import lead_text, log_event
from app.crm.db import session
from app.crm.models import InboundMessage, Lead
from app.graph.build import get_graph
from app.delivery import outbox, templates
from app.graph.nodes.actions import _handover
from app.graph.nodes.common import first_name, load
from app.guards import guard
from app.schemas import Status
from sqlalchemy import select


TIMEOUT = "__clarification_timeout__"


def _cfg(lead_id: str) -> dict:
    return {"configurable": {"thread_id": lead_id}}


def is_waiting(lead_id: str) -> bool:
    return bool(get_graph().get_state(_cfg(lead_id)).next)


def process(lead_id: str, *, on_update=None) -> dict:
    """Run (or resume) the agent graph. `on_update(node, update)` powers the live UI stream."""
    g = get_graph()
    cfg = _cfg(lead_id)
    with session() as s:
        lead = s.get(Lead, lead_id)
        status = lead.status
        last = s.scalars(select(InboundMessage).where(InboundMessage.lead_id == lead_id)
                         .order_by(InboundMessage.received_at.desc(), InboundMessage.created_at.desc())).first()
        text = last.text if last else ""
    # a reply to the slot offer books the meeting directly
    if status == Status.follow_up_sent.value and (c := booking.parse_choice(text)) and \
            (lead.clarification or {}).get("slots"):
        return {"action": "booked", **booking.confirm(lead_id, c)}
    # any other reply to the offer ("does Tuesday 12 work?") needs a person: we never invent availability
    if status == Status.follow_up_sent.value and (lead.clarification or {}).get("slots") and \
            not (lead.clarification or {}).get("booked") and not is_waiting(lead_id):
        g_ = guard.check(text)
        if not (g_.opt_out or g_.sensitive or g_.injection):
            _handover(lead_id, "lead replied to the meeting offer with their own time or question: a person should confirm")
            _, c = load(lead_id)
            outbox.deliver(lead_id, "handover_ack", templates.render("handover_ack", name=first_name(c)))
            return {"action": "handover", "route": "human_review"}
    inp = Command(resume=text or True) if is_waiting(lead_id) else {"lead_id": lead_id, "trail": []}
    final = {}
    for chunk in g.stream(inp, cfg, stream_mode="updates"):
        for node, update in chunk.items():
            if node == "__interrupt__":
                if on_update:
                    on_update("clarify", {"waiting": True})
                continue
            final.update(update or {})
            if on_update:
                on_update(node, update or {})
    state = g.get_state(cfg)
    return {"action": "paused" if state.next else "done", **{k: v for k, v in state.values.items() if k != "trail"},
            "trail": state.values.get("trail", [])}


def clarification_timeout(lead_id: str) -> dict:
    """Called by a scheduler after CLARIFY_TIMEOUT_H without a reply: score conservatively."""
    if not is_waiting(lead_id):
        return {"action": "not_waiting"}
    for _ in get_graph().stream(Command(resume=TIMEOUT), _cfg(lead_id), stream_mode="updates"):
        pass
    state = get_graph().get_state(_cfg(lead_id))
    return {"action": "done", **{k: v for k, v in state.values.items() if k != "trail"},
            "trail": state.values.get("trail", [])}

"""Clarifier agent: asks at most two questions, then pauses the graph until the lead replies."""
from types import SimpleNamespace

from langgraph.types import interrupt

from app.delivery import outbox, templates
from app.graph.nodes.common import first_name, load
from app.crm.activity import log_event
from app.crm.db import session
from app.crm.models import Lead
from app.delivery.senders import pick_channel
from app.schemas import Extraction

QUESTIONS = {
    "need": "What kind of service are you looking for (website, app, online store, marketing, automation)?",
    "budget": "Do you have an approximate budget in mind?",
    "timeline": "When would you like to get started?",
}
SKIP_INTENTS = {"spam", "student", "job_seeker", "exploring", "existing_client"}


def missing(e: Extraction) -> list[str]:
    out = []
    if e.service_category in ("unknown",):
        out.append("need")
    if e.budget_inr is None:
        out.append("budget")
    if e.timeline_days is None:
        out.append("timeline")
    return out


def should_ask(state, e: Extraction, channel: str) -> bool:
    if state.get("asked") or e.intent in SKIP_INTENTS or channel == "none" or (state.get("guard") or {}).get("injection"):
        return False
    m = missing(e)
    return "need" in m or len(m) >= 2


def clarify_node(state):
    e = Extraction(**state["extraction"])
    lead, contact = load(state["lead_id"])
    if not should_ask(state, e, pick_channel(SimpleNamespace(**contact))):
        return {"settled": True, "no_reply": bool(state.get("no_reply")) or (bool(missing(e)) and bool(state.get("asked"))),
                "trail": ["clarify:skip"]}
    qs = " ".join(QUESTIONS[k] for k in missing(e)[:2])
    outbox.deliver(state["lead_id"], "clarify",
                   templates.render("clarify", name=first_name(contact), questions=qs), step=1)
    with session() as s:
        row = s.get(Lead, state["lead_id"])
        row.clarification = {**(row.clarification or {}), "asked": missing(e)[:2]}
        log_event(s, state["lead_id"], "clarification_requested", asked=missing(e)[:2])
    answer = interrupt({"waiting_for": "lead_reply", "asked": missing(e)[:2]})   # resumes with the reply text
    reply = None if answer == "__clarification_timeout__" else answer
    return {"asked": True, "settled": reply is None, "no_reply": reply is None, "trail": ["clarify:asked", "clarify:replied" if reply else "clarify:timeout"]}


def after_clarify(state) -> str:
    # a real reply carries new facts, so extract again; a timeout or a settled stage goes on to scoring
    return "score" if state.get("settled") else "qualify"

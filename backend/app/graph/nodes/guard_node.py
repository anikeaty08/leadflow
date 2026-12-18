"""Guard agent: opt-out, sensitive cases, injection flag. Runs before any LLM call."""
from app.crm.activity import audit, log_event, transition
from app.crm.db import session
from app.crm.models import Lead
from app.crm import ingest as _ingest  # noqa: F401  (keeps import order explicit)
from app.crm.activity import latest_text, lead_text
from app.graph.nodes.common import load
from app.guards import guard
from app.schemas import Status

TERMINAL_FOR_AUTOMATION = (Status.handed_over.value, Status.meeting_booked.value, Status.opted_out.value)


def guard_node(state):
    lid = state["lead_id"]
    lead, _ = load(lid)
    with session() as s_:
        wants_out = guard.check(latest_text(s_, lid)).opt_out
    if lead["status"] in TERMINAL_FOR_AUTOMATION and not (wants_out and lead["status"] != Status.opted_out.value):
        with session() as s:
            log_event(s, lid, "message_received_no_automation", status=lead["status"])
            audit(s, lid, "guard", decision="noop", action=f"status={lead['status']}")
        return {"route": "noop", "trail": ["guard:noop"]}
    with session() as s:
        text, latest = lead_text(s, lid), latest_text(s, lid)
    g = guard.check(text)
    latest_g = guard.check(latest)                 # "STOP" must work no matter how long the thread already is
    if latest_g.opt_out:
        g.opt_out = True
        g.matched = sorted(set(g.matched) | set(latest_g.matched))
    with session() as s:
        row = s.get(Lead, lid)
        flags = set(row.flags or [])
        if g.injection:
            flags.add("injection_attempt")
        if g.sensitive:
            flags.add(f"sensitive:{g.sensitive_kind}")
        row.flags = sorted(flags)
        audit(s, lid, "guard", input={"text": text}, output=g.model_dump(),
              decision="opt_out" if g.opt_out else "sensitive" if g.sensitive else "clean")
    out = {"guard": g.model_dump(), "trail": ["guard"]}
    if g.opt_out:
        out["route"] = "opted_out"
    elif g.sensitive:
        out.update(route="human_review", human_reason=f"sensitive: {g.sensitive_kind}")
    return out


def after_guard(state) -> str:
    return {"noop": "end", "opted_out": "opt_out", "human_review": "handover"}.get(state.get("route"), "qualify")

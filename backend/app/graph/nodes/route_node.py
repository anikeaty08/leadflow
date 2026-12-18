"""Supervisor: turns the score into exactly one next agent. Pure code, no LLM."""
from app.crm.activity import audit
from app.crm.db import session
from app.crm.models import Lead
from app.schemas import ScoreResult


NO_NURTURE = {"spam", "student", "job_seeker", "abuse", "opt_out"}


def decide(sc: ScoreResult, reachable: bool, intent: str = "other") -> str:
    if sc.needs_human:
        return "human_review"
    if sc.tier.value == "hot":
        return "book_meeting"
    if sc.tier.value == "warm":
        return "follow_up"
    return "nurture" if sc.points >= 20 and reachable and intent not in NO_NURTURE else "park"


def route_node(state):
    from app.graph.nodes.common import load
    _, c = load(state["lead_id"])
    sc = ScoreResult(**state["score"])
    route = decide(sc, bool(c["email"] or c["phone"] or c["telegram_chat_id"]),
                   (state.get("extraction") or {}).get("intent", "other"))
    with session() as s:
        s.get(Lead, state["lead_id"]).route = route
        audit(s, state["lead_id"], "route", decision=route, action=sc.human_reason or sc.tier.value)
    out = {"route": route, "trail": [f"route:{route}"]}
    if route == "human_review":
        out["human_reason"] = sc.human_reason or "needs review"
    return out


def after_route(state) -> str:
    return state["route"]

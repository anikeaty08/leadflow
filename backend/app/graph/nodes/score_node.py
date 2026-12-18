"""Scorer agent: deterministic rubric over extracted facts."""
from types import SimpleNamespace

from app.crm.activity import audit, log_event, transition
from app.crm.db import session
from app.crm.models import Lead
from app.graph.nodes.common import load
from app.schemas import Extraction, GuardResult, Status
from app.scoring.engine import score


def score_node(state):
    lid = state["lead_id"]
    _, c = load(lid)
    res = score(Extraction(**state["extraction"]), GuardResult(**state.get("guard", {})),
                has_email=bool(c["email"]), has_phone=bool(c["phone"]),
                has_chat=bool(c["telegram_chat_id"] or c["instagram_handle"]),
                no_reply=bool(state.get("no_reply")), fallback=bool(state.get("fallback")))
    with session() as s:
        row = s.get(Lead, lid)
        row.tier, row.points, row.confidence = res.tier.value, res.points, res.confidence
        row.reason, row.signals = res.reason, res.signals
        transition(s, row, Status.scored, res.reason)
        audit(s, lid, "score", input={"signals_source": "extraction"}, output=res.model_dump(),
              decision=f"{res.tier.value}/{res.points}/conf={res.confidence}")
        log_event(s, lid, "scored", tier=res.tier.value, points=res.points, confidence=res.confidence)
    return {"score": res.model_dump(mode="json"), "trail": [f"score:{res.tier.value}"]}

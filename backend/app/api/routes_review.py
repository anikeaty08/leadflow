"""Human review inbox. Decisions are stored as labelled outcomes (feedback loop for the rubric)."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api.serializers import lead_out
from app.crm.activity import audit, log_event
from app.crm.db import session
from app.crm.models import Contact, HumanReview, Lead, OutboxMessage, now
from app.delivery import outbox

router = APIRouter(prefix="/api/reviews", tags=["review"])


class Decision(BaseModel):
    tier: str                      # hot | warm | cold: the human's own call
    note: str | None = None
    decided_by: str = "reviewer"


@router.get("")
def open_reviews(state: str = "open"):
    with session() as s:
        rows = list(s.scalars(select(HumanReview).where(HumanReview.state == state)))
        rows.sort(key=lambda r: (r.priority != "urgent", r.created_at))     # urgent first, then oldest
        out = []
        for r in rows:
            l = s.get(Lead, r.lead_id)
            out.append({"id": r.id, "reason": r.reason, "priority": r.priority, "state": r.state,
                        "decision_tier": r.decision_tier, "note": r.note, "created_at": r.created_at,
                        "lead": lead_out(l, s.get(Contact, l.contact_id))})
        return out


@router.post("/{review_id}/decide")
def decide(review_id: str, d: Decision):
    if d.tier not in ("hot", "warm", "cold"):
        raise HTTPException(422, "tier must be hot, warm or cold")
    with session() as s:
        r = s.get(HumanReview, review_id)
        if not r or r.state != "open":
            raise HTTPException(404, "open review not found")
        l = s.get(Lead, r.lead_id)
        r.state, r.decision_tier, r.decided_by, r.note, r.decided_at = "resolved", d.tier, d.decided_by, d.note, now()
        log_event(s, l.id, "human_decision", ai_tier=l.tier, human_tier=d.tier, by=d.decided_by)
        audit(s, l.id, "human_review", decision=f"human={d.tier} ai={l.tier}", action="outcome recorded")
        return {"ok": True, "ai_tier": l.tier, "human_tier": d.tier}


class HumanReply(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    by: str = "reviewer"


leads_router = APIRouter(prefix="/api/leads", tags=["review"])


@leads_router.post("/{lead_id}/reply")
def human_reply(lead_id: str, r: HumanReply):
    """A person answers the lead directly. The text is written by the person, sent on the lead's own channel,
    and still passes the outbox (never to an opted-out contact, logged and retried like any message)."""
    with session() as s:
        lead = s.get(Lead, lead_id)
        if not lead:
            raise HTTPException(404, "lead not found")
        step = 1 + s.scalar(select(func.count()).select_from(OutboxMessage).where(OutboxMessage.lead_id == lead_id))
    result = outbox.deliver(lead_id, "human_reply", r.text.strip(), step=step, counts=False)
    with session() as s:
        audit(s, lead_id, "human_reply", decision=result, action=f"by={r.by}")
    if result != "sent":
        raise HTTPException(409, f"message not sent: {result}")
    return {"ok": True}

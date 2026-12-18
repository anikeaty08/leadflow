from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy import func, select

from app.api import events
from app.api.serializers import contact_out, lead_out
from app.crm.db import session
from app.crm.models import (AuditLog, Contact, ErrorItem, Event, HumanReview, InboundMessage, Lead,
                            OutboxMessage)
from app.graph import runner

router = APIRouter(prefix="/api", tags=["leads"])


@router.get("/leads")
def list_leads(status: str | None = None, tier: str | None = None, limit: int = 100):
    with session() as s:
        q = select(Lead).order_by(Lead.updated_at.desc()).limit(min(limit, 500))
        if status:
            q = q.where(Lead.status == status)
        if tier:
            q = q.where(Lead.tier == tier)
        return [lead_out(l, s.get(Contact, l.contact_id)) for l in s.scalars(q)]


@router.get("/leads/{lead_id}")
def lead_detail(lead_id: str):
    with session() as s:
        l = s.get(Lead, lead_id)
        if not l:
            raise HTTPException(404, "lead not found")
        rows = lambda m, o: s.scalars(select(m).where(m.lead_id == lead_id).order_by(o)).all()  # noqa: E731
        return {
            **lead_out(l, s.get(Contact, l.contact_id)),
            "messages": [{"source": m.source, "channel": m.channel_detail, "text": m.text, "at": m.received_at}
                         for m in rows(InboundMessage, InboundMessage.received_at)],
            "events": [{"kind": e.kind, "detail": e.detail, "at": e.at} for e in rows(Event, Event.id)],
            "audit": [{"node": a.node, "decision": a.decision, "action": a.action, "model": a.model,
                       "prompt_version": a.prompt_version, "latency_ms": a.latency_ms, "tokens_in": a.tokens_in,
                       "tokens_out": a.tokens_out, "output": a.output, "at": a.at} for a in rows(AuditLog, AuditLog.id)],
            "outbox": [{"template": o.template_id, "channel": o.channel, "status": o.status, "body": o.body,
                        "sent_at": o.sent_at} for o in rows(OutboxMessage, OutboxMessage.created_at)],
        }


@router.post("/leads/{lead_id}/clarification-timeout", status_code=202)
def clarification_timeout(lead_id: str, bg: BackgroundTasks):
    """Scheduler hook: no reply within CLARIFY_TIMEOUT_H -> score conservatively."""
    def go():
        res = runner.clarification_timeout(lead_id)
        events.publish("done", lead_id, action=res.get("action"), route=res.get("route"))
    bg.add_task(go)
    return {"accepted": True}


@router.get("/stats")
def stats():
    with session() as s:
        by = lambda col: dict(s.execute(select(col, func.count()).group_by(col)).all())  # noqa: E731
        total = s.scalar(select(func.count()).select_from(Lead)) or 0
        reviews = s.scalars(select(HumanReview).where(HumanReview.decision_tier.is_not(None))).all()
        agree = [1 for r in reviews if r.decision_tier == (s.get(Lead, r.lead_id).tier)]
        return {
            "leads": total, "by_status": by(Lead.status), "by_tier": by(Lead.tier),
            "open_reviews": s.scalar(select(func.count()).select_from(HumanReview).where(HumanReview.state == "open")),
            "errors_open": s.scalar(select(func.count()).select_from(ErrorItem).where(ErrorItem.resolved.is_(False))),
            "messages_sent": s.scalar(select(func.count()).select_from(OutboxMessage).where(OutboxMessage.status == "sent")),
            "human_agreement": round(len(agree) / len(reviews), 2) if reviews else None,
        }


@router.get("/errors")
def errors():
    with session() as s:
        return [{"id": e.id, "lead_id": e.lead_id, "stage": e.stage, "error": e.error, "attempts": e.attempts,
                 "at": e.at} for e in s.scalars(select(ErrorItem).order_by(ErrorItem.id.desc()).limit(100))]

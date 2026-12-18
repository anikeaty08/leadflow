"""Status changes, timeline events, audit rows and the error queue."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.crm import status as sm
from app.crm.db import session
from app.crm.models import AuditLog, ErrorItem, Event, InboundMessage, Lead
from app.crm.pii import mask_obj, mask_text
from app.schemas import Status


def transition(s: Session, lead: Lead, target: Status, why: str = "") -> None:
    """The only way status changes. Raises InvalidTransition."""
    if lead.status == target.value:
        return
    sm.check(lead.status, target)
    s.add(Event(lead_id=lead.id, kind="status", detail={"from": lead.status, "to": target.value, "why": why}))
    lead.status = target.value


def log_event(s: Session, lead_id: str, kind: str, **detail) -> None:
    s.add(Event(lead_id=lead_id, kind=kind, detail=mask_obj(detail)))


def audit(s: Session, lead_id: str | None, node: str, *, input=None, output=None, decision=None,
          action=None, model=None, prompt_version=None, latency_ms=None, tokens_in=None,
          tokens_out=None) -> None:
    s.add(AuditLog(lead_id=lead_id, node=node, input=mask_obj(input or {}), output=mask_obj(output or {}),
                   decision=decision, action=action, model=model, prompt_version=prompt_version,
                   latency_ms=latency_ms, tokens_in=tokens_in, tokens_out=tokens_out))


def push_error(lead_id: str | None, stage: str, error: Exception | str, payload: dict | None = None) -> None:
    with session() as s:
        s.add(ErrorItem(lead_id=lead_id, stage=stage, error=mask_text(str(error))[:2000],
                        payload=mask_obj(payload or {})))


def lead_text(s: Session, lead_id: str) -> str:
    msgs = s.scalars(select(InboundMessage).where(InboundMessage.lead_id == lead_id)
                     .order_by(InboundMessage.received_at, InboundMessage.created_at)).all()
    return "\n---\n".join(m.text for m in msgs)


def latest_text(s: Session, lead_id: str) -> str:
    """The most recent thing the lead wrote (opt-out and sensitive checks look at this, not the whole thread)."""
    m = s.scalars(select(InboundMessage).where(InboundMessage.lead_id == lead_id)
                  .order_by(InboundMessage.received_at.desc(), InboundMessage.created_at.desc())).first()
    return m.text if m else ""

"""CRM persistence: SQLite locally, Postgres (Supabase/RDS) in production via DATABASE_URL."""
from __future__ import annotations

import hashlib
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import (JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text,
                        UniqueConstraint, create_engine, or_, select)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.config import get_settings
from app.crm import status as sm
from app.crm.pii import mask_obj, mask_text
from app.schemas import LeadIn, Status


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return uuid.uuid4().hex[:12]


class Base(DeclarativeBase):
    pass


class Contact(Base):
    __tablename__ = "contacts"
    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=new_id)
    name: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(200), index=True)
    phone: Mapped[str | None] = mapped_column(String(20), index=True)
    instagram_handle: Mapped[str | None] = mapped_column(String(80), index=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(40), index=True)
    company: Mapped[str | None] = mapped_column(String(160))
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Lead(Base):
    __tablename__ = "leads"
    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=new_id)
    contact_id: Mapped[str] = mapped_column(ForeignKey("contacts.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default=Status.new.value, index=True)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    tier: Mapped[str | None] = mapped_column(String(8))
    points: Mapped[int | None] = mapped_column(Integer)
    confidence: Mapped[float | None] = mapped_column(Float)
    reason: Mapped[str | None] = mapped_column(Text)
    signals: Mapped[dict] = mapped_column(JSON, default=dict)
    extraction: Mapped[dict] = mapped_column(JSON, default=dict)
    route: Mapped[str | None] = mapped_column(String(20))
    owner: Mapped[str] = mapped_column(String(60), default="agent")
    flags: Mapped[list] = mapped_column(JSON, default=list)          # injection, sensitive:*, ...
    clarification: Mapped[dict] = mapped_column(JSON, default=dict)  # questions, asked_at, answered
    automated_sent: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class InboundMessage(Base):
    __tablename__ = "inbound_messages"
    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=new_id)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id"), index=True)
    source: Mapped[str] = mapped_column(String(12))
    channel_detail: Mapped[str | None] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class WebhookReceipt(Base):
    """Idempotency: one row per (source, external id). A repeat is a no-op."""
    __tablename__ = "webhook_receipts"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    lead_id: Mapped[str | None] = mapped_column(String(12))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Event(Base):
    """Activity history shown on the lead timeline."""
    __tablename__ = "lead_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lead_id: Mapped[str | None] = mapped_column(String(12), index=True)
    node: Mapped[str] = mapped_column(String(40))
    input: Mapped[dict] = mapped_column(JSON, default=dict)
    output: Mapped[dict] = mapped_column(JSON, default=dict)
    decision: Mapped[str | None] = mapped_column(String(120))
    action: Mapped[str | None] = mapped_column(String(120))
    model: Mapped[str | None] = mapped_column(String(60))
    prompt_version: Mapped[str | None] = mapped_column(String(20))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    tokens_in: Mapped[int | None] = mapped_column(Integer)
    tokens_out: Mapped[int | None] = mapped_column(Integer)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class OutboxMessage(Base):
    __tablename__ = "outbox"
    __table_args__ = (UniqueConstraint("lead_id", "template_id", "step", name="uq_outbox_once"),)
    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=new_id)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id"), index=True)
    template_id: Mapped[str] = mapped_column(String(40))
    step: Mapped[int] = mapped_column(Integer, default=1)
    channel: Mapped[str] = mapped_column(String(12))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12), default="queued")  # queued|sent|failed|blocked
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ErrorItem(Base):
    __tablename__ = "error_queue"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lead_id: Mapped[str | None] = mapped_column(String(12), index=True)
    stage: Mapped[str] = mapped_column(String(40))
    error: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    attempts: Mapped[int] = mapped_column(Integer, default=1)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class HumanReview(Base):
    __tablename__ = "human_reviews"
    id: Mapped[str] = mapped_column(String(12), primary_key=True, default=new_id)
    lead_id: Mapped[str] = mapped_column(ForeignKey("leads.id"), index=True)
    reason: Mapped[str] = mapped_column(String(200))
    priority: Mapped[str] = mapped_column(String(10), default="normal")  # urgent|normal
    state: Mapped[str] = mapped_column(String(12), default="open")      # open|resolved
    decision_tier: Mapped[str | None] = mapped_column(String(8))         # human's tier (feedback loop)
    decided_by: Mapped[str | None] = mapped_column(String(60))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ------------------------------------------------------------------ engine

_engine = None
_Session: sessionmaker | None = None


def init_db(url: str | None = None):
    global _engine, _Session
    url = url or get_settings().database_url
    kw = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {"pool_pre_ping": True}
    _engine = create_engine(url, **kw)
    Base.metadata.create_all(_engine)
    _Session = sessionmaker(_engine, expire_on_commit=False)
    return _engine


@contextmanager
def session() -> Session:
    if _Session is None:
        init_db()
    s = _Session()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


# ------------------------------------------------------------------ operations

def receipt_key(lead: LeadIn) -> str:
    return hashlib.sha256(f"{lead.source.value}:{lead.external_id}".encode()).hexdigest()


def find_contact(s: Session, lead: LeadIn) -> Contact | None:
    conds = []
    if lead.email:
        conds.append(Contact.email == lead.email)
    if lead.phone:
        conds.append(Contact.phone == lead.phone)
    if lead.instagram_handle:
        conds.append(Contact.instagram_handle == lead.instagram_handle)
    if lead.telegram_chat_id:
        conds.append(Contact.telegram_chat_id == lead.telegram_chat_id)
    if not conds:
        return None
    return s.scalars(select(Contact).where(or_(*conds)).order_by(Contact.created_at)).first()


def ingest(lead: LeadIn) -> tuple[str | None, str]:
    """Idempotent, de-duplicating write of an inbound lead.

    Returns (lead_id, outcome) with outcome in: created | merged | duplicate_webhook.
    """
    key = receipt_key(lead)
    with session() as s:
        if s.get(WebhookReceipt, key):
            return s.get(WebhookReceipt, key).lead_id, "duplicate_webhook"
        contact = find_contact(s, lead)
        outcome = "merged"
        if contact is None:
            contact = Contact(name=lead.name, email=lead.email, phone=lead.phone,
                              instagram_handle=lead.instagram_handle,
                              telegram_chat_id=lead.telegram_chat_id, company=lead.company)
            s.add(contact)
            s.flush()
            outcome = "created"
        else:  # fill identifiers we did not have yet
            for f in ("name", "email", "phone", "instagram_handle", "telegram_chat_id", "company"):
                if not getattr(contact, f) and getattr(lead, f):
                    setattr(contact, f, getattr(lead, f))
        rec = s.scalars(select(Lead).where(Lead.contact_id == contact.id)
                        .order_by(Lead.created_at.desc())).first()
        if rec is None:
            rec = Lead(contact_id=contact.id, sources=[lead.source.value])
            s.add(rec)
            s.flush()
            outcome = "created"
        elif lead.source.value not in rec.sources:
            rec.sources = [*rec.sources, lead.source.value]
        s.add(InboundMessage(lead_id=rec.id, source=lead.source.value,
                             channel_detail=lead.channel_detail, text=lead.message,
                             received_at=lead.received_at))
        s.add(Event(lead_id=rec.id, kind="captured" if outcome == "created" else "merged",
                    detail={"source": lead.source.value, "channel": lead.channel_detail}))
        s.add(WebhookReceipt(key=key, lead_id=rec.id))
        try:
            s.flush()
        except IntegrityError:  # concurrent duplicate webhook won the race
            s.rollback()
            return None, "duplicate_webhook"
        return rec.id, outcome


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
                     .order_by(InboundMessage.received_at)).all()
    return "\n---\n".join(m.text for m in msgs)

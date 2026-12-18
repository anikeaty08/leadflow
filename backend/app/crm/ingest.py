"""Idempotent, de-duplicating ingestion of normalised leads."""
from __future__ import annotations

import hashlib

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crm.db import session
from app.crm.models import Contact, Event, InboundMessage, Lead, WebhookReceipt
from app.schemas import LeadIn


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

"""The only way a message leaves the system.

Guarantees: one message per (lead, template, step); never to an opted-out contact;
at most MAX_AUTOMATED_MESSAGES per lead; failed sends retry then land in the error queue.
"""
from __future__ import annotations

import time

from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.crm.activity import log_event, push_error
from app.crm.db import session
from app.crm.models import Contact, Lead, OutboxMessage, now
from app.delivery import senders
from app.schemas import Status

RETRIES = 3


def deliver(lead_id: str, template_id: str, body: str, *, step: int = 1, counts: bool = True) -> str:
    """Returns: sent | blocked_opt_out | blocked_limit | duplicate | failed."""
    s = get_settings()
    with session() as db:
        lead = db.get(Lead, lead_id)
        contact = db.get(Contact, lead.contact_id)
        if contact.opted_out or lead.status == Status.opted_out.value:
            log_event(db, lead_id, "message_blocked", reason="opted_out", template=template_id)
            return "blocked_opt_out"
        if counts and lead.automated_sent >= s.max_automated_messages:
            log_event(db, lead_id, "message_blocked", reason="rate_limit", template=template_id)
            return "blocked_limit"
        channel = senders.pick_channel(contact)
        msg = OutboxMessage(lead_id=lead_id, template_id=template_id, step=step, channel=channel, body=body)
        db.add(msg)
        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            return "duplicate"
        msg_id = msg.id
        snapshot = Contact(telegram_chat_id=contact.telegram_chat_id, email=contact.email)

    error = None
    mode = "simulated"
    for attempt in range(1, RETRIES + 1):
        try:
            mode = senders.send(channel, snapshot, body)
            error = None
            break
        except senders.DeliveryError as e:
            error = str(e)
            time.sleep(0.2 * attempt)

    with session() as db:
        msg = db.get(OutboxMessage, msg_id)
        msg.attempts = attempt
        if error:
            msg.status, msg.error = "failed", error
            push_error(lead_id, "delivery", error, {"template": template_id, "channel": channel})
            log_event(db, lead_id, "delivery_failed", template=template_id, channel=channel)
            return "failed"
        msg.status, msg.sent_at = "sent", now()
        if counts:
            db.get(Lead, lead_id).automated_sent += 1
        log_event(db, lead_id, "message_sent", template=template_id, channel=channel, mode=mode, body=body)
        return "sent"

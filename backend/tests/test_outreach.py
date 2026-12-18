from datetime import datetime

import pytest

from app.booking.slots import IST, label, next_slots
from app.crm import db
from app.crm.db import session
from app.crm.models import Contact, ErrorItem, Lead, OutboxMessage
from app.delivery import outbox, senders, templates
from sqlalchemy import func, select


def make_lead(**contact):
    with session() as s:
        c = Contact(**{"email": "a@b.co", **contact})
        s.add(c); s.flush()
        lead = Lead(contact_id=c.id); s.add(lead); s.flush()
        return lead.id, c.id


def test_template_sanitises_slots():
    out = templates.render("warm_followup", name="Riya\n{evil}", need="site http://x.co/pay")
    assert "{" not in out and "http" not in out and "\n" not in out.split("thanks")[0]


def test_send_once_and_rate_limit(monkeypatch):
    lid, _ = make_lead()
    assert outbox.deliver(lid, "warm_followup", "hi") == "sent"
    assert outbox.deliver(lid, "warm_followup", "hi") == "duplicate"        # same template + step
    for i, t in enumerate(("cold_nurture", "clarify"), start=1):
        assert outbox.deliver(lid, t, "x") == "sent"
    assert outbox.deliver(lid, "handover_ack", "x") == "blocked_limit"      # 3 automated max
    with session() as s:
        assert s.scalar(select(func.count()).select_from(OutboxMessage)) == 3


def test_opted_out_never_messaged():
    lid, cid = make_lead()
    with session() as s:
        s.get(Contact, cid).opted_out = True
    assert outbox.deliver(lid, "warm_followup", "hi") == "blocked_opt_out"
    with session() as s:
        assert s.scalar(select(func.count()).select_from(OutboxMessage)) == 0


def test_failed_delivery_retries_then_error_queue(monkeypatch):
    lid, _ = make_lead()
    calls = []
    def boom(ch, c, b):
        calls.append(1); raise senders.DeliveryError("down")
    monkeypatch.setattr(senders, "send", boom)
    monkeypatch.setattr(outbox.time, "sleep", lambda s: None)
    assert outbox.deliver(lid, "warm_followup", "hi") == "failed"
    assert len(calls) == outbox.RETRIES
    with session() as s:
        assert s.scalar(select(func.count()).select_from(ErrorItem)) == 1
        assert s.get(Lead, lid).automated_sent == 0


def test_slots_are_future_weekdays():
    slots = next_slots(3, datetime(2026, 12, 18, 10, 0, tzinfo=IST))   # a Friday
    assert all(s.weekday() < 5 for s in slots) and slots[0].date().isoformat() == "2026-12-21"
    assert "IST" in label(slots[0])


def test_unnamed_lead_gets_natural_wording():
    from app.delivery import templates
    assert templates.render("hot_confirm", name="there", slot="Tue 22 Dec", link="").startswith("Confirmed. Your")
    assert templates.render("hot_confirm", name="Priya", slot="Tue 22 Dec", link="").startswith("Confirmed, Priya.")
    assert templates.render("warm_followup", name="there", need="a website").startswith("Hi there,")

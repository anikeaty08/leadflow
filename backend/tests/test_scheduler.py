from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app import scheduler
from app.channels import from_telegram
from app.crm.db import session
from app.crm.models import HumanReview, Lead
from tests.test_graph_e2e import graph, hot_lead_with_offer, submit  # noqa: F401  (reuse the fake-LLM fixture)


def later(h):
    return datetime.now(timezone.utc) + timedelta(hours=h)


def test_unanswered_clarification_is_scored_conservatively_after_timeout():
    lid, _, r = submit(from_telegram({"update_id": 20, "message": {"date": 1766000200, "chat": {"id": 77}, "from": {"first_name": "Mo"},
                                      "text": "need an app"}}))
    assert r["action"] == "paused"
    assert scheduler.sweep(later(1)) == {"scored_without_reply": 0, "offers_escalated": 0}      # too early
    assert scheduler.sweep(later(25))["scored_without_reply"] == 1
    with session() as s:
        assert s.get(Lead, lid).tier in ("cold", "warm") and "no reply" in (s.get(Lead, lid).reason or "")


def test_unanswered_meeting_offer_is_escalated_once():
    lid = hot_lead_with_offer()
    assert scheduler.sweep(later(25))["offers_escalated"] == 1
    assert scheduler.sweep(later(26))["offers_escalated"] == 0                                    # not repeated
    with session() as s:
        assert s.get(Lead, lid).status == "handed_over"
        assert len(s.scalars(select(HumanReview).where(HumanReview.lead_id == lid)).all()) == 1

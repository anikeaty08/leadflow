import pytest
from sqlalchemy import func, select

import app.channels as n
from app.crm.db import session
from app.crm.ingest import ingest
from app.crm.models import Contact, InboundMessage, Lead
from app.crm.pii import mask_text
from app.crm.status import InvalidTransition, check
from app.schemas import Source, Status
from tests.conftest import ig_dm, web_form


def test_instagram_dm_normalises():
    [lead] = n.from_instagram(ig_dm("m1", "Need an app, mail me at Riya@Example.com or +91 98765 43210"))
    assert lead.source is Source.instagram and lead.channel_detail == "dm"
    assert lead.email == "riya@example.com" and lead.phone == "+919876543210"
    assert lead.instagram_handle == "riya.builds"


def test_instagram_leadform_and_comment():
    payload = {"object": "instagram", "entry": [{"id": "p", "time": 1766000000, "changes": [
        {"field": "leadgen", "value": {"leadgen_id": 77, "field_data": [
            {"name": "full_name", "values": ["Arjun Rao"]}, {"name": "email", "values": ["arjun@rao.in"]},
            {"name": "requirement", "values": ["CRM integration"]}, {"name": "budget", "values": ["3 lakh"]}]}},
        {"field": "comments", "value": {"id": "c9", "text": "price?", "from": {"username": "@Zed"}}}]}]}
    form, comment = n.from_instagram(payload)
    assert form.channel_detail == "lead_form" and "Budget: 3 lakh" in form.message
    assert comment.instagram_handle == "zed"


def test_website_form_and_bad_payloads():
    lead = n.from_website(web_form("w1", "Website revamp", email="A@B.co", phone="98765 43210", budget="50k"))
    assert lead.phone == "+919876543210" and "Budget: 50k" in lead.message
    with pytest.raises(n.PayloadError):
        n.from_website({"message": "no id"})
    with pytest.raises(n.PayloadError):
        n.from_instagram({"object": "page"})


def test_dedupe_across_channels_and_idempotency():
    [ig] = n.from_instagram(ig_dm("m1", "hi, need a site. riya@example.com"))
    web = n.from_website(web_form("w1", "Following up my DM", email="riya@example.com", phone="9876543210"))
    id1, o1 = ingest(ig)
    id2, o2 = ingest(web)
    id3, o3 = ingest(web)  # same webhook replayed
    assert (o1, o2, o3) == ("created", "merged", "duplicate_webhook")
    assert id1 == id2 == id3
    with session() as s:
        assert s.scalar(select(func.count()).select_from(Lead)) == 1
        assert s.scalar(select(func.count()).select_from(InboundMessage)) == 2
        assert sorted(s.get(Lead, id1).sources) == ["instagram", "website"]
        assert s.get(Contact, s.get(Lead, id1).contact_id).phone == "+919876543210"


def test_status_machine_enforced():
    assert check(Status.new, Status.qualifying) is Status.qualifying
    with pytest.raises(InvalidTransition):
        check(Status.new, Status.meeting_booked)
    with pytest.raises(InvalidTransition):
        check(Status.opted_out, Status.follow_up_sent)


def test_pii_masking():
    out = mask_text("mail riya@example.com call +919876543210")
    assert "riya@example.com" not in out and "9876543210" not in out

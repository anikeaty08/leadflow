import json
import time

import pytest
from fastapi.testclient import TestClient

from app.api.security import sign
from app.config import get_settings
from app.graph import build
from tests.conftest import ig_dm, web_form
from tests.test_graph_e2e import fake_llm


@pytest.fixture
def client(tmp_path, monkeypatch):
    from app.graph.nodes import qualify_node
    monkeypatch.setattr(qualify_node, "extract", fake_llm)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path/'api.db'}")
    get_settings.cache_clear(); build.reset_graph()
    from app.main import create_app
    with TestClient(create_app()) as c:
        yield c
    build.reset_graph()


def wait(pred, tries=60):
    for _ in range(tries):
        r = pred()
        if r:
            return r
        time.sleep(0.1)


def test_website_webhook_end_to_end(client):
    body = web_form("w1", "founder, need a Shopify store in 2 weeks, budget 3 lakh", name="Neha Rao", email="neha@fitbox.in")
    assert client.post("/webhooks/website", json=body).status_code == 202
    leads = wait(lambda: [l for l in client.get("/api/leads").json() if l["tier"] and l["status"] == "follow_up_sent"])
    assert leads and leads[0]["tier"] == "hot" and leads[0]["contact"]["email"] == "n***@f***.in"
    d = client.get(f"/api/leads/{leads[0]['id']}").json()
    assert [o["template"] for o in d["outbox"]] == ["hot_offer_slots"]
    assert {"guard", "qualify", "score", "route"} <= {a["node"] for a in d["audit"]}
    client.post("/webhooks/website", json=body)          # repeated webhook is a no-op
    time.sleep(0.5)
    assert len(client.get("/api/leads").json()) == 1
    assert client.get("/api/stats").json()["messages_sent"] == 1


def test_instagram_and_bad_payload(client):
    assert client.post("/webhooks/instagram", json=ig_dm("m1", "need an app, budget 2 lakh")).status_code == 202
    assert client.post("/webhooks/instagram", json={"object": "page"}).status_code == 422
    assert client.post("/webhooks/website", json={"nope": 1}).status_code == 422


def test_signature_enforced_when_secret_set(client, monkeypatch):
    monkeypatch.setenv("WEBHOOK_SHARED_SECRET", "s3cret"); get_settings.cache_clear()
    body = json.dumps(web_form("w9", "need a site", email="a@b.co")).encode()
    assert client.post("/webhooks/website", content=body).status_code == 401
    ok = client.post("/webhooks/website", content=body, headers={"x-hub-signature-256": sign(body, "s3cret")})
    assert ok.status_code == 202


def test_review_inbox_records_human_outcome(client):
    client.post("/webhooks/website", json=web_form("w1", "This is a scam, refund me or I call a lawyer", email="x@y.co"))
    rev = wait(lambda: client.get("/api/reviews").json())
    assert rev[0]["priority"] == "urgent"
    ok = client.post(f"/api/reviews/{rev[0]['id']}/decide", json={"tier": "cold", "note": "complaint, not a buyer"})
    assert ok.json()["human_tier"] == "cold"
    assert client.get("/api/reviews").json() == []
    assert client.post(f"/api/reviews/{rev[0]['id']}/decide", json={"tier": "hot"}).status_code == 404


def test_simulator_and_meta_handshake(client, monkeypatch):
    monkeypatch.setenv("WEBHOOK_SHARED_SECRET", "tok"); get_settings.cache_clear()
    assert client.get("/webhooks/instagram", params={"hub.mode": "subscribe", "hub.verify_token": "tok", "hub.challenge": "42"}).text == "42"
    assert client.get("/webhooks/instagram", params={"hub.mode": "subscribe", "hub.verify_token": "bad"}).status_code == 403
    monkeypatch.setenv("WEBHOOK_SHARED_SECRET", "change-me"); get_settings.cache_clear()
    r = client.post("/api/simulate", json={"source": "website", "payload": web_form("s1", "need a website, budget 1 lakh", email="s@s.co")})
    assert r.status_code == 202 and client.post("/api/simulate", json={"source": "fax", "payload": {}}).status_code == 422


def test_simulator_is_rate_limited_per_visitor():
    from fastapi.testclient import TestClient
    from app.api import ratelimit
    from app.main import create_app
    ratelimit._hits.clear()
    c = TestClient(create_app())
    body = {"source": "website", "payload": {"submission_id": "rl", "message": "hello there friend", "email": "rl@x.io"}}
    codes = [c.post("/api/simulate", json={**body, "payload": {**body["payload"], "submission_id": f"rl{i}"}},
                    headers={"x-forwarded-for": "9.9.9.9"}).status_code for i in range(14)]
    assert codes[:12] == [202] * 12 and codes[12:] == [429, 429]
    assert c.post("/api/simulate", json=body, headers={"x-forwarded-for": "8.8.8.8"}).status_code == 202   # others unaffected
    ratelimit._hits.clear()


def test_human_can_reply_to_a_handed_over_lead_but_not_an_opted_out_one():
    from fastapi.testclient import TestClient
    from app.main import create_app
    c = TestClient(create_app())
    body = {"submission_id": "hr1", "message": "If you don't respond today my lawyer will send a legal notice.",
            "name": "Litig Sharma", "email": "litig@mail.com"}
    c.post("/webhooks/website", json=body)
    lead = c.get("/api/leads").json()[0]
    assert lead["status"] == "handed_over"
    ok = c.post(f"/api/leads/{lead['id']}/reply", json={"text": "Hi, this is Sam from the team. I'm sorry about the delay: can I call you today?"})
    assert ok.status_code == 200
    thread = c.get(f"/api/leads/{lead['id']}").json()["outbox"]
    assert thread[-1]["template"] == "human_reply" and "Sam" in thread[-1]["body"]
    # an opted-out contact can never be messaged, even by a person
    c.post("/webhooks/website", json={"submission_id": "hr2", "message": "STOP", "name": "Litig Sharma", "email": "litig@mail.com"})
    assert c.post(f"/api/leads/{lead['id']}/reply", json={"text": "one more thing"}).status_code == 409

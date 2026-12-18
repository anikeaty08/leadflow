from app.channels import telegram_poller as tp


def upd(uid, text, chat=555):
    return {"update_id": uid, "message": {"date": 1766000000, "text": text, "chat": {"id": chat},
                                          "from": {"first_name": "Asha", "last_name": "K"}}}


def test_start_sends_welcome_and_creates_no_lead(monkeypatch):
    sent, leads = [], []
    monkeypatch.setattr(tp, "_api", lambda tok, method, **kw: sent.append((method, kw)) or {})
    assert tp.handle_update(upd(1, "/start"), "t", leads.append) == "welcome"
    assert sent[0][0] == "sendMessage" and sent[0][1]["chat_id"] == 555 and not leads


def test_text_becomes_a_lead_with_chat_id(monkeypatch):
    monkeypatch.setattr(tp, "_api", lambda *a, **k: {})
    leads = []
    assert tp.handle_update(upd(2, "Need a shop site, budget 2 lakh"), "t", leads.append) == "lead"
    assert leads[0].telegram_chat_id == "555" and leads[0].source.value == "telegram"


def test_non_text_update_is_ignored(monkeypatch):
    monkeypatch.setattr(tp, "_api", lambda *a, **k: {})
    assert tp.handle_update({"update_id": 3, "message": {"chat": {"id": 1}, "sticker": {}}}, "t", lambda l: None) == "ignored"


def test_poller_not_started_without_real_delivery(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "x")
    from app.config import get_settings
    get_settings.cache_clear()
    assert tp.start() is None            # tests run with DELIVERY_MODE=log

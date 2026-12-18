import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["LLM_MODE"] = "off"          # tests never call the network
os.environ["DELIVERY_MODE"] = "log"


@pytest.fixture(autouse=True)
def fresh_db(tmp_path):
    from app.config import get_settings
    from app.crm import store
    get_settings.cache_clear()
    store.init_db(f"sqlite:///{tmp_path / 'test.db'}")
    yield


def ig_dm(mid: str, text: str, username: str = "riya.builds", ts: int = 1766000000000) -> dict:
    return {"object": "instagram", "entry": [{"id": "page1", "time": ts, "messaging": [{
        "sender": {"id": "u-" + username, "username": username}, "recipient": {"id": "page1"},
        "timestamp": ts, "message": {"mid": mid, "text": text}}]}]}


def web_form(sid: str, message: str, **kw) -> dict:
    return {"submission_id": sid, "submitted_at": "2026-12-18T10:00:00Z", "message": message, **kw}

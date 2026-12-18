"""Create a Google Calendar event with a Meet link. Simulated when credentials are absent."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import httpx

from app.config import get_settings


def _access_token() -> str:
    s = get_settings()
    r = httpx.post("https://oauth2.googleapis.com/token", timeout=10, data={
        "client_id": s.google_client_id, "client_secret": s.google_client_secret,
        "refresh_token": s.google_refresh_token, "grant_type": "refresh_token"})
    r.raise_for_status()
    return r.json()["access_token"]


def create_meeting(start: datetime, attendee_email: str | None, name: str) -> dict:
    """Returns {"link": str|None, "event_id": str|None, "mode": "real"|"simulated"}."""
    s = get_settings()
    if not (s.google_client_id and s.google_refresh_token):
        return {"link": None, "event_id": None, "mode": "simulated"}
    body = {
        "summary": f"Consultation with {name}",
        "start": {"dateTime": start.isoformat()}, "end": {"dateTime": (start + timedelta(minutes=30)).isoformat()},
        "attendees": [{"email": attendee_email}] if attendee_email else [],
        "conferenceData": {"createRequest": {"requestId": uuid.uuid4().hex,
                                             "conferenceSolutionKey": {"type": "hangoutsMeet"}}},
    }
    r = httpx.post(f"https://www.googleapis.com/calendar/v3/calendars/{s.google_calendar_id}/events",
                   params={"conferenceDataVersion": 1, "sendUpdates": "all"},
                   headers={"Authorization": f"Bearer {_access_token()}"}, json=body, timeout=15)
    r.raise_for_status()
    ev = r.json()
    return {"link": ev.get("hangoutLink"), "event_id": ev.get("id"), "mode": "real"}

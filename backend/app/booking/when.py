"""Reads a time a lead proposes ("tue 22 dec 12 pm", "tomorrow 3pm") and checks it against working hours."""
from __future__ import annotations

import re
from datetime import datetime, time, timedelta

from app.booking.slots import IST

OPEN, CLOSE = time(10, 0), time(18, 0)            # weekdays, IST; a consultation must start and end inside this
MAX_DAYS_AHEAD = 21
DAYS = {d: i for i, d in enumerate(["mon", "tue", "wed", "thu", "fri", "sat", "sun"])}
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b|\b([01]?\d|2[0-3]):([0-5]\d)\b", re.I)
DATE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", re.I)
DATE_US = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s*(\d{1,2})(?:st|nd|rd|th)?\b", re.I)
WEEKDAY = re.compile(r"\b(mon|tue|wed|thu|fri|sat|sun)[a-z]*\b", re.I)


def parse_requested(text: str, now: datetime | None = None) -> datetime | None:
    """A concrete IST datetime the lead asked for, or None if the message does not name both a day and a time."""
    now = (now or datetime.now(IST)).astimezone(IST)
    t = (text or "").lower()
    tm = TIME.search(t)
    if not tm:
        return None
    if tm.group(3):
        hour, minute = int(tm.group(1)) % 12 + (12 if tm.group(3).lower() == "pm" else 0), int(tm.group(2) or 0)
    else:
        hour, minute = int(tm.group(4)), int(tm.group(5))
    day = None
    if "tomorrow" in t:
        day = now.date() + timedelta(days=1)
    elif m := DATE.search(t):
        day = _date(int(m.group(1)), MONTHS[m.group(2)[:3].lower()], now)
    elif m := DATE_US.search(t):
        day = _date(int(m.group(2)), MONTHS[m.group(1)[:3].lower()], now)
    elif m := WEEKDAY.search(t):
        ahead = (DAYS[m.group(1)[:3].lower()] - now.weekday()) % 7 or 7
        day = now.date() + timedelta(days=ahead)
    if day is None:
        return None
    return datetime.combine(day, time(hour, minute), IST)


def _date(d: int, mon: int, now: datetime):
    try:
        out = datetime(now.year, mon, d).date()
    except ValueError:
        return None
    return out if out >= now.date() else out.replace(year=now.year + 1)


def check(start: datetime, now: datetime | None = None, minutes: int = 30) -> str | None:
    """None if bookable, else the reason it is not."""
    now = (now or datetime.now(IST)).astimezone(IST)
    end = start + timedelta(minutes=minutes)
    if start < now + timedelta(hours=12):
        return "too soon"
    if start > now + timedelta(days=MAX_DAYS_AHEAD):
        return "too far ahead"
    if start.weekday() >= 5:
        return "weekend"
    if start.time() < OPEN or end.time() > CLOSE or end.date() != start.date():
        return "outside working hours"
    return None

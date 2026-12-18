"""Candidate consultation slots from a configured availability window (not invented per lead)."""
from datetime import datetime, time, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    IST = ZoneInfo("Asia/Kolkata")
except Exception:                                   # tzdata missing on some Windows installs
    IST = timezone(timedelta(hours=5, minutes=30))

HOURS = (time(11, 0), time(15, 0))


def next_slots(n: int = 3, start: datetime | None = None) -> list[datetime]:
    cur = (start or datetime.now(IST)).astimezone(IST)
    out: list[datetime] = []
    day = cur.date() + timedelta(days=1)
    while len(out) < n:
        if day.weekday() < 5:
            for h in HOURS:
                if len(out) < n:
                    out.append(datetime.combine(day, h, IST))
        day += timedelta(days=1)
    return out


def label(dt: datetime) -> str:
    return dt.astimezone(IST).strftime("%a %d %b, %I:%M %p IST")

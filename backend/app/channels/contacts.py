"""Shared parsing helpers: contact normalisation and timestamps."""
from __future__ import annotations

import re
from datetime import datetime, timezone

import phonenumbers

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s-]{8,14}\d)")


class PayloadError(ValueError):
    pass


def norm_email(v: str | None) -> str | None:
    if not v:
        return None
    m = EMAIL_RE.search(v.strip().lower())
    return m.group(0) if m else None


def norm_phone(v: str | None, region: str = "IN") -> str | None:
    if not v:
        return None
    try:
        p = phonenumbers.parse(v, region)
    except phonenumbers.NumberParseException:
        return None
    if not phonenumbers.is_valid_number(p):
        return None
    return phonenumbers.format_number(p, phonenumbers.PhoneNumberFormat.E164)


def norm_handle(v: str | None) -> str | None:
    return v.strip().lstrip("@").lower() if v else None


def parse_ts(v) -> datetime:
    if v is None:
        return datetime.now(timezone.utc)
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000 if v > 1e11 else v, timezone.utc)
    return datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def contacts_from_text(text: str) -> tuple[str | None, str | None]:
    email = norm_email(text)
    phone = None
    for m in PHONE_RE.finditer(text):
        phone = norm_phone(m.group(0))
        if phone:
            break
    return email, phone

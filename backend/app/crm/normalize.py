"""Turn channel payloads into one LeadIn schema.

Instagram payloads follow the Meta Graph webhook shape (messaging / comments /
leadgen), so a real Meta app can be pointed at the same endpoint later.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

import phonenumbers

from app.schemas import LeadIn, Source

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


def _ts(v) -> datetime:
    if v is None:
        return datetime.now(timezone.utc)
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v / 1000 if v > 1e11 else v, timezone.utc)
    return datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def _contacts_from_text(text: str) -> tuple[str | None, str | None]:
    email = norm_email(text)
    phone = None
    for m in PHONE_RE.finditer(text):
        phone = norm_phone(m.group(0))
        if phone:
            break
    return email, phone


def from_instagram(payload: dict) -> list[LeadIn]:
    """Meta-style webhook: one delivery can carry several events."""
    if payload.get("object") != "instagram" or "entry" not in payload:
        raise PayloadError("not an instagram webhook payload")
    leads: list[LeadIn] = []
    for entry in payload["entry"]:
        for ev in entry.get("messaging", []):
            msg = ev.get("message") or {}
            if not msg.get("text") or msg.get("is_echo"):
                continue
            sender = ev.get("sender", {})
            email, phone = _contacts_from_text(msg["text"])
            leads.append(LeadIn(
                source=Source.instagram, external_id=msg["mid"], received_at=_ts(ev.get("timestamp")),
                name=sender.get("name"), instagram_handle=norm_handle(sender.get("username")),
                email=email, phone=phone, message=msg["text"], channel_detail="dm", raw=ev,
            ))
        for ch in entry.get("changes", []):
            val = ch.get("value", {})
            if ch.get("field") == "comments":
                frm = val.get("from", {})
                email, phone = _contacts_from_text(val.get("text", ""))
                leads.append(LeadIn(
                    source=Source.instagram, external_id=val["id"], received_at=_ts(entry.get("time")),
                    instagram_handle=norm_handle(frm.get("username")), email=email, phone=phone,
                    message=val.get("text", ""), channel_detail="comment", raw=ch,
                ))
            elif ch.get("field") == "leadgen":
                f = {d["name"]: (d.get("values") or [""])[0] for d in val.get("field_data", [])}
                labelled = (("message", ""), ("requirement", ""), ("budget", "Budget: "), ("timeline", "Timeline: "))
                text = " | ".join(f"{lab}{f[k]}" for k, lab in labelled if f.get(k))
                leads.append(LeadIn(
                    source=Source.instagram, external_id=str(val["leadgen_id"]), received_at=_ts(val.get("created_time")),
                    name=f.get("full_name"), email=norm_email(f.get("email")), phone=norm_phone(f.get("phone_number")),
                    instagram_handle=norm_handle(f.get("instagram_username")), company=f.get("company_name"),
                    message=text or "(lead form, no message)", channel_detail="lead_form", raw=ch,
                ))
    if not leads:
        raise PayloadError("instagram payload had no usable events")
    return leads


def from_website(payload: dict) -> LeadIn:
    if not payload.get("submission_id") or not payload.get("message"):
        raise PayloadError("website form needs submission_id and message")
    extra = [f"{k.title()}: {payload[k]}" for k in ("budget", "timeline") if payload.get(k)]
    msg = payload["message"] + (" | " + " | ".join(extra) if extra else "")
    email, phone = norm_email(payload.get("email")), norm_phone(payload.get("phone"))
    if not (email or phone):
        email, phone = _contacts_from_text(payload["message"])
    return LeadIn(
        source=Source.website, external_id=str(payload["submission_id"]),
        received_at=_ts(payload.get("submitted_at")), name=payload.get("name"),
        email=email, phone=phone, instagram_handle=norm_handle(payload.get("instagram")),
        company=payload.get("company"), message=msg, channel_detail="contact_form", raw=payload,
    )


def from_telegram(update: dict) -> LeadIn:
    msg = update.get("message") or {}
    if not msg.get("text"):
        raise PayloadError("telegram update without text")
    frm = msg.get("from", {})
    email, phone = _contacts_from_text(msg["text"])
    return LeadIn(
        source=Source.telegram, external_id=f"tg-{update['update_id']}", received_at=_ts(msg.get("date")),
        name=" ".join(x for x in (frm.get("first_name"), frm.get("last_name")) if x) or None,
        telegram_chat_id=str(msg["chat"]["id"]), email=email, phone=phone,
        message=msg["text"], channel_detail="telegram", raw=update,
    )

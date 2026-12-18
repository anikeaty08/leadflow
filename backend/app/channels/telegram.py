"""Telegram bot updates (lead replies and new enquiries)."""
from app.channels.contacts import PayloadError, contacts_from_text, norm_email, norm_handle, norm_phone, parse_ts
from app.schemas import LeadIn, Source


def from_telegram(update: dict) -> LeadIn:
    msg = update.get("message") or {}
    if not msg.get("text"):
        raise PayloadError("telegram update without text")
    frm = msg.get("from", {})
    email, phone = contacts_from_text(msg["text"])
    return LeadIn(
        source=Source.telegram, external_id=f"tg-{update['update_id']}", received_at=parse_ts(msg.get("date")),
        name=" ".join(x for x in (frm.get("first_name"), frm.get("last_name")) if x) or None,
        telegram_chat_id=str(msg["chat"]["id"]), email=email, phone=phone,
        message=msg["text"], channel_detail="telegram", raw=update,
    )

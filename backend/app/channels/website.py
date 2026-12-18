"""Website contact-form submissions."""
from app.channels.contacts import PayloadError, contacts_from_text, norm_email, norm_handle, norm_phone, parse_ts
from app.schemas import LeadIn, Source


def from_website(payload: dict) -> LeadIn:
    if not payload.get("submission_id") or not payload.get("message"):
        raise PayloadError("website form needs submission_id and message")
    extra = [f"{k.title()}: {payload[k]}" for k in ("budget", "timeline") if payload.get(k)]
    msg = payload["message"] + (" | " + " | ".join(extra) if extra else "")
    email, phone = norm_email(payload.get("email")), norm_phone(payload.get("phone"))
    if not (email or phone):
        email, phone = contacts_from_text(payload["message"])
    return LeadIn(
        source=Source.website, external_id=str(payload["submission_id"]),
        received_at=parse_ts(payload.get("submitted_at")), name=payload.get("name"),
        email=email, phone=phone, instagram_handle=norm_handle(payload.get("instagram")),
        company=payload.get("company"), message=msg, channel_detail="contact_form", raw=payload,
    )

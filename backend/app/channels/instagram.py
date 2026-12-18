"""Instagram webhooks in the Meta Graph shape (DM, comment, lead form)."""
from app.channels.contacts import PayloadError, contacts_from_text, norm_email, norm_handle, norm_phone, parse_ts
from app.schemas import LeadIn, Source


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
            email, phone = contacts_from_text(msg["text"])
            leads.append(LeadIn(
                source=Source.instagram, external_id=msg["mid"], received_at=parse_ts(ev.get("timestamp")),
                name=sender.get("name"), instagram_handle=norm_handle(sender.get("username")),
                email=email, phone=phone, message=msg["text"], channel_detail="dm", raw=ev,
            ))
        for ch in entry.get("changes", []):
            val = ch.get("value", {})
            if ch.get("field") == "comments":
                frm = val.get("from", {})
                email, phone = contacts_from_text(val.get("text", ""))
                leads.append(LeadIn(
                    source=Source.instagram, external_id=val["id"], received_at=parse_ts(entry.get("time")),
                    instagram_handle=norm_handle(frm.get("username")), email=email, phone=phone,
                    message=val.get("text", ""), channel_detail="comment", raw=ch,
                ))
            elif ch.get("field") == "leadgen":
                f = {d["name"]: (d.get("values") or [""])[0] for d in val.get("field_data", [])}
                labelled = (("message", ""), ("requirement", ""), ("budget", "Budget: "), ("timeline", "Timeline: "))
                text = " | ".join(f"{lab}{f[k]}" for k, lab in labelled if f.get(k))
                leads.append(LeadIn(
                    source=Source.instagram, external_id=str(val["leadgen_id"]), received_at=parse_ts(val.get("created_time")),
                    name=f.get("full_name"), email=norm_email(f.get("email")), phone=norm_phone(f.get("phone_number")),
                    instagram_handle=norm_handle(f.get("instagram_username")), company=f.get("company_name"),
                    message=text or "(lead form, no message)", channel_detail="lead_form", raw=ch,
                ))
    if not leads:
        raise PayloadError("instagram payload had no usable events")
    return leads

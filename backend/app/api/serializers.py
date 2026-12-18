"""API shapes. Contact details are masked; the UI never needs raw PII."""
from app.crm.models import Contact, Lead
from app.crm.pii import mask_email, mask_phone


def contact_out(c: Contact) -> dict:
    return {"id": c.id, "name": c.name, "email": mask_email(c.email), "phone": mask_phone(c.phone),
            "instagram": c.instagram_handle, "telegram": bool(c.telegram_chat_id), "company": c.company,
            "opted_out": c.opted_out}


def lead_out(l: Lead, c: Contact | None = None) -> dict:
    return {"id": l.id, "status": l.status, "tier": l.tier, "points": l.points, "confidence": l.confidence,
            "reason": l.reason, "route": l.route, "owner": l.owner, "sources": l.sources, "flags": l.flags,
            "signals": l.signals, "extraction": l.extraction, "automated_sent": l.automated_sent,
            "created_at": l.created_at, "updated_at": l.updated_at, **({"contact": contact_out(c)} if c else {})}

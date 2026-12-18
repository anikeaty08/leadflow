"""Helpers shared by agent nodes."""
from app.crm.db import session
from app.crm.models import Contact, Lead


def load(lead_id: str):
    """Returns plain dicts so nodes never hold ORM objects across sessions."""
    with session() as s:
        lead = s.get(Lead, lead_id)
        c = s.get(Contact, lead.contact_id)
        return (
            {"id": lead.id, "status": lead.status, "flags": list(lead.flags or []),
             "sources": list(lead.sources or []), "clarification": dict(lead.clarification or {})},
            {"id": c.id, "name": c.name, "email": c.email, "phone": c.phone,
             "instagram_handle": c.instagram_handle, "telegram_chat_id": c.telegram_chat_id,
             "opted_out": c.opted_out},
        )


def first_name(contact: dict) -> str:
    return (contact.get("name") or "").split(" ")[0] or "there"

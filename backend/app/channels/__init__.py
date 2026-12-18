"""Channel adapters: every payload becomes a LeadIn."""
from app.channels.contacts import PayloadError
from app.channels.instagram import from_instagram
from app.channels.telegram import from_telegram
from app.channels.website import from_website

__all__ = ["PayloadError", "from_instagram", "from_telegram", "from_website"]

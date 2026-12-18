"""Channel senders. Simulated (logged) by default, real Telegram when DELIVERY_MODE=real."""
from __future__ import annotations

import httpx

from app.config import get_settings


class DeliveryError(Exception):
    pass


def pick_channel(contact) -> str:
    if contact.telegram_chat_id:
        return "telegram"
    if contact.email:
        return "email"
    if contact.instagram_handle:
        return "instagram"
    return "none"


def send(channel: str, contact, body: str) -> str:
    """Returns the delivery mode used: 'real' or 'simulated'. Raises DeliveryError."""
    s = get_settings()
    if channel == "none":
        raise DeliveryError("no reachable channel for this contact")
    if s.delivery_mode == "real" and channel == "telegram" and s.telegram_bot_token:
        try:
            r = httpx.post(f"https://api.telegram.org/bot{s.telegram_bot_token}/sendMessage",
                           json={"chat_id": contact.telegram_chat_id, "text": body}, timeout=10)
            if r.status_code != 200:
                raise DeliveryError(f"telegram {r.status_code}")
        except httpx.HTTPError as e:
            raise DeliveryError(f"telegram transport: {type(e).__name__}") from e
        return "real"
    # email / Instagram DM are simulated: Meta needs business approval and email needs a verified domain
    return "simulated"

"""Normalised inbound lead, whatever the channel."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.enums import Source


class LeadIn(BaseModel):
    """Normalised inbound lead, whatever the channel."""
    source: Source
    external_id: str                  # message / submission id from the channel
    received_at: datetime
    name: str | None = None
    email: str | None = None
    phone: str | None = None          # E.164
    instagram_handle: str | None = None
    telegram_chat_id: str | None = None
    company: str | None = None
    message: str
    channel_detail: str | None = None  # dm | comment | lead_form | contact_form
    raw: dict = Field(default_factory=dict)

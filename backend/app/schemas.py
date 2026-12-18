"""Single source of truth for lead data shapes."""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class Source(str, Enum):
    instagram = "instagram"
    website = "website"
    telegram = "telegram"


class Status(str, Enum):
    new = "new"
    qualifying = "qualifying"          # extraction / waiting for clarification
    scored = "scored"
    follow_up_sent = "follow_up_sent"
    meeting_booked = "meeting_booked"
    nurture = "nurture"
    handed_over = "handed_over"
    closed = "closed"
    opted_out = "opted_out"


class Tier(str, Enum):
    hot = "hot"
    warm = "warm"
    cold = "cold"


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


# --------------------- LLM extraction contract ---------------------

class Extraction(BaseModel):
    """What the LLM is allowed to produce: facts stated in the lead, nothing else.

    It never outputs a score. Unknown => null. `evidence` quotes the lead text.
    """
    need: str | None = Field(None, description="Service the lead wants, in their words, <=20 words")
    service_category: Literal[
        "website", "mobile_app", "ecommerce", "marketing", "ai_automation",
        "custom_software", "design", "other", "out_of_scope", "unknown"
    ] = "unknown"
    budget_text: str | None = Field(None, description="Budget exactly as stated, else null")
    budget_inr: int | None = Field(None, description="Budget converted to INR if stated (1 lakh=100000), else null")
    timeline_text: str | None = None
    timeline_days: int | None = Field(None, description="Days until they want to start/finish, if stated")
    is_decision_maker: bool | None = Field(None, description="True only if they say they own/decide (founder, owner, director, CEO, head)")
    role: str | None = None
    company: str | None = None
    location: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    language: str = Field("en", description="ISO code of the main language, e.g. en, hi, hinglish")
    intent: Literal[
        "buying", "exploring", "job_seeker", "student", "spam", "complaint",
        "legal", "abuse", "opt_out", "human_request", "existing_client", "other"
    ] = "other"
    urgency_words: list[str] = Field(default_factory=list, description="Literal urgency phrases from the lead")
    evidence: list[str] = Field(default_factory=list, description="Short verbatim quotes supporting the fields")
    extraction_confidence: float = Field(0.5, ge=0, le=1)


class ScoreResult(BaseModel):
    tier: Tier
    points: int
    confidence: float
    signals: dict[str, int]           # signal -> points awarded
    reason: str
    needs_human: bool = False
    human_reason: str | None = None


class GuardResult(BaseModel):
    sensitive: bool = False
    sensitive_kind: str | None = None  # complaint | legal | abuse | human_request
    injection: bool = False
    opt_out: bool = False
    matched: list[str] = Field(default_factory=list)


RouteName = Literal["book_meeting", "follow_up", "nurture", "park", "human_review", "opted_out", "noop"]

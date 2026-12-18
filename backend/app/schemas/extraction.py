"""The LLM extraction contract: facts only, never a score."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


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

"""Outputs of the deterministic stages: guard, score, route."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.enums import Tier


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

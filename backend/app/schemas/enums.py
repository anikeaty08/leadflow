"""Enumerations shared across the app."""
from enum import Enum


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

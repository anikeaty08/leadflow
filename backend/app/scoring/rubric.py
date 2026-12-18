"""Scoring rubric: weights and per-signal point functions (documented in docs/scoring-rubric.md).

Each signal returns (points, label). Points come only from extracted facts.
"""
from app.schemas import Extraction

WEIGHTS = {"need": 25, "budget": 20, "timeline": 20, "authority": 15, "fit": 10, "reachable": 10}
IN_SCOPE = {"website", "mobile_app", "ecommerce", "marketing", "ai_automation", "custom_software", "design"}


def need(e: Extraction) -> tuple[int, str]:
    if e.service_category in IN_SCOPE:
        return 25, f"clear need ({e.service_category})"
    if e.intent == "buying":
        return 10, "buying intent, need unclear"
    return 0, "no clear need"


def budget(e: Extraction) -> tuple[int, str]:
    b = e.budget_inr
    if b is None:
        return 0, "no budget stated"
    if b >= 100_000:
        return 20, f"budget ₹{b:,}"
    if b >= 25_000:
        return 12, f"modest budget ₹{b:,}"
    return 4, f"very small budget ₹{b:,}"


def timeline(e: Extraction) -> tuple[int, str]:
    d = e.timeline_days
    if d is None:
        return 0, "no timeline"
    if d <= 30:
        return 20, f"starts within {d} days"
    if d <= 90:
        return 10, f"timeline ~{d} days"
    return 3, "no urgency"


def authority(e: Extraction) -> tuple[int, str]:
    if e.is_decision_maker is True:
        return 15, "decision-maker"
    if e.is_decision_maker is False:
        return 3, "not the decision-maker"
    return 0, "authority unknown"


def fit(e: Extraction) -> tuple[int, str]:
    pts = (5 if e.company else 0) + (5 if e.location else 0)
    return pts, "company/location given" if pts else "no company or location"


def reachable(has_email: bool, has_phone: bool, has_chat: bool) -> tuple[int, str]:
    if has_email or has_phone:
        return 10, "direct contact given"
    if has_chat:
        return 6, "reachable in chat only"
    return 0, "no way to reach"


# intent -> highest points the lead may reach, however polite the message looks
INTENT_CAP = {"spam": 10, "student": 20, "job_seeker": 15, "exploring": 39, "existing_client": 60,
              "complaint": 39, "legal": 39, "abuse": 10, "opt_out": 0}

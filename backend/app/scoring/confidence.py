"""Calibrated confidence: how sure we are of the tier, not how hot the lead is."""
from app.schemas import Extraction

SIGNALS = 6


def confidence(e: Extraction, known_signals: int, *, no_reply: bool = False, fallback: bool = False) -> float:
    """60% extraction certainty + 40% completeness of the six rubric signals."""
    c = 0.6 * e.extraction_confidence + 0.4 * (known_signals / SIGNALS)
    if no_reply:
        c -= 0.1
    if fallback:
        c = min(c, 0.55)
    return round(max(0.0, min(1.0, c)), 2)

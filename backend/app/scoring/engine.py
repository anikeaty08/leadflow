"""Deterministic scoring. The LLM never sees or sets the score."""
from __future__ import annotations

from app.config import get_settings
from app.schemas import Extraction, GuardResult, ScoreResult, Tier
from app.scoring import confidence as conf
from app.scoring import reason as why
from app.scoring import rubric as r


def score(e: Extraction, guard: GuardResult, *, has_email: bool = False, has_phone: bool = False,
          has_chat: bool = False, no_reply: bool = False, fallback: bool = False) -> ScoreResult:
    s = get_settings()
    parts = {
        "need": r.need(e), "budget": r.budget(e), "timeline": r.timeline(e),
        "authority": r.authority(e), "fit": r.fit(e),
        "reachable": r.reachable(has_email or bool(e.contact_email), has_phone or bool(e.contact_phone), has_chat),
    }
    signals = {k: v[0] for k, v in parts.items()}
    labels = {k: v[1] for k, v in parts.items()}
    points = sum(signals.values())
    flags: list[str] = []

    cap = r.INTENT_CAP.get(e.intent)
    if cap is not None and points > cap:
        points = cap
        flags.append(f"capped by intent={e.intent}")
    if guard.injection:
        flags.append("prompt-injection attempt ignored")

    # Hot-recall protection: a clearly buying lead just under the cutoff with urgency is promoted
    near_hot = (points >= s.hot_threshold - s.hot_margin and e.intent == "buying"
                and bool(e.urgency_words or (e.timeline_days or 999) <= 14))
    tier = (Tier.hot if points >= s.hot_threshold or near_hot
            else Tier.warm if points >= s.warm_threshold else Tier.cold)
    if near_hot and points < s.hot_threshold:
        flags.append("promoted to hot: within margin + urgency")

    known = sum(1 for v in signals.values() if v > 0)
    confidence = conf.confidence(e, known, no_reply=no_reply, fallback=fallback)

    needs_human, human_reason = False, None
    if no_reply:
        flags.append("no reply to clarification")
        if tier is Tier.hot:               # never silently downgrade a possible hot lead
            needs_human, human_reason = True, "possible hot lead with missing details and no reply"
        tier = tier if tier is not Tier.hot else Tier.warm
    if confidence < s.min_confidence and not needs_human:
        needs_human, human_reason = True, f"low confidence ({confidence})"
    if guard.sensitive:
        needs_human, human_reason = True, f"sensitive: {guard.sensitive_kind}"

    return ScoreResult(tier=tier, points=points, confidence=confidence, signals=signals,
                       reason=why.build(tier.value, points, labels, flags),
                       needs_human=needs_human, human_reason=human_reason)

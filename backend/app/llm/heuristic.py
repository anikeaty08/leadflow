"""Deterministic rule-based extractor.

Used as the fallback when the LLM times out or keeps returning invalid output,
and when LLM_MODE=off (tests, offline demo). Deliberately conservative: it
lowers extraction_confidence so fallback leads lean towards human review.
"""
import re

from app.channels.contacts import contacts_from_text
from app.schemas import Extraction

_CATS = [
    ("ecommerce", r"shopify|woocommerce|e-?commerce|online store|d2c|store"),
    ("mobile_app", r"\bapp\b|android|ios|mobile application|flutter|react native"),
    ("ai_automation", r"\bai\b|chatbot|automation|automate|llm|gpt|agent|whatsapp bot"),
    ("marketing", r"seo|marketing|ads|social media|instagram growth|branding campaign|leads gen"),
    ("design", r"logo|ui/?ux|figma|design"),
    ("custom_software", r"crm|erp|dashboard|software|portal|saas|integration|backend"),
    ("website", r"website|site|landing page|web ?page|wordpress|webflow"),
]
_OUT = r"followers|likes|crypto|loan|repair my (?:laptop|phone)|hiring|internship|job|resume"


def _budget(t: str) -> tuple[str | None, int | None]:
    for m in re.finditer(r"(?i)(₹|rs\.?\s?|inr\s?|\$|usd\s?)?(\d+(?:[.,]\d+)?)\s*(lakhs?|lacs?|l\b|k\b|cr\b|crores?|thousand)?", t):
        cur, num, unit = m.group(1), m.group(2), (m.group(3) or "").lower()
        if not (cur or unit):
            continue
        v = float(num.replace(",", ""))
        mult = {"l": 1e5, "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "k": 1e3, "thousand": 1e3,
                "cr": 1e7, "crore": 1e7, "crores": 1e7}.get(unit, 1)
        inr = v * mult * (85 if cur and ("$" in cur or "usd" in cur.lower()) else 1)
        if inr >= 1000:
            return m.group(0).strip(), int(inr)
    return None, None


def _timeline(t: str) -> tuple[str | None, int | None]:
    rules = [(r"asap|urgent|immediately|this week|jaldi|within (?:a|one) week", 7), (r"next week", 14),
             (r"(\d+)\s*days?", None), (r"(\d+)\s*weeks?", None), (r"this month|end of (?:the )?month", 30),
             (r"(\d+)\s*months?", None), (r"next month", 45), (r"next quarter", 90),
             (r"no rush|someday|just (?:exploring|browsing|looking)|later", 180)]
    for rx, days in rules:
        if m := re.search(rf"(?i)\b(?:{rx})\b", t):
            if days is None:
                n = int(m.group(1))
                days = n if "day" in rx else n * 7 if "week" in rx else n * 30
            return m.group(0), days
    return None, None


def extract(text: str) -> Extraction:
    t = text or ""
    low = t.lower()
    budget_text, budget = _budget(t)
    tl_text, tl_days = _timeline(t)
    cat = next((c for c, rx in _CATS if re.search(rx, low)), "unknown")
    if re.search(_OUT, low):
        cat = "out_of_scope"
    dm = True if re.search(r"\b(founder|co-?founder|owner|ceo|director|i run|my (?:company|business|startup|brand)|mera business)\b", low) \
        else False if re.search(r"\b(intern|student|need approval|my boss|my manager will)\b", low) else None
    if re.search(r"crypto|followers|promotion offer|earn \$|click here", low):
        intent = "spam"
    elif re.search(r"\b(student|college|assignment|final year|project for)\b", low):
        intent = "student"
    elif re.search(r"\b(job|internship|hiring|resume|cv)\b", low):
        intent = "job_seeker"
    elif re.search(r"just (?:browsing|looking|exploring)|curious|someday", low):
        intent = "exploring"
    elif cat not in ("unknown", "out_of_scope") or budget:
        intent = "buying"
    else:
        intent = "other"
    hinglish = len(re.findall(r"\b(hai|chahiye|kya|mujhe|mera|karna|bhai|jaldi|nahi|ke liye|kitna)\b", low))
    lang = "hi" if re.search(r"[\u0900-\u097F]", t) else "hinglish" if hinglish >= 2 else "en"
    email, phone = contacts_from_text(t)
    words = len(t.split())
    return Extraction(
        need=(t[:120] if cat not in ("unknown",) else None), service_category=cat,
        budget_text=budget_text, budget_inr=budget, timeline_text=tl_text, timeline_days=tl_days,
        is_decision_maker=dm, language=lang, intent=intent, contact_email=email, contact_phone=phone,
        urgency_words=[tl_text] if tl_days and tl_days <= 14 else [],
        evidence=[x for x in (budget_text, tl_text) if x],
        extraction_confidence=0.2 if words <= 3 else 0.45,
    )

"""Approved message templates. Follow-ups never contain generated facts.

Only whitelisted slots are filled, and slot values are sanitised (no URLs, no
newlines, length-capped), so a lead cannot smuggle text into what we send.
Nothing here states prices, discounts, delivery dates or availability beyond
the slots the booking module itself offers.
"""
import re

TEMPLATES: dict[str, str] = {
    "hot_offer_slots": (
        "Hi {name}, thanks for reaching out about {need}. We'd love to discuss it on a short call. "
        "Which of these times suits you? Reply with 1, 2 or 3.\n{slots}"),
    "hot_confirm": "Confirmed, {name}. Your consultation is booked for {slot}.{link}",
    "hot_no_slot": "No problem, {name}. Reply with a day and time that works for you and a teammate will confirm it.",
    "hot_time_retry": (
        "Thanks, {name}. We can only meet on weekdays between 10:00 AM and 6:00 PM IST, with at least half a day's notice. "
        "Would one of these work? Reply with 1, 2 or 3.\n{slots}"),
    "faq_answer": "{answer} {next}",
    "warm_followup": (
        "Hi {name}, thanks for your interest in {need}. To point you to the right person, could you "
        "share your approximate budget and when you'd like to start? Reply STOP to opt out."),
    "cold_nurture": (
        "Hi {name}, thanks for getting in touch. We'll keep your details on file and reach out if "
        "something relevant comes up. Reply STOP to opt out."),
    "clarify": "Hi {name}, thanks for your message. {questions} Reply STOP to opt out.",
    "handover_ack": "Hi {name}, thanks for your message. A member of our team will get back to you personally.",
    "opt_out_ack": "You're unsubscribed and we won't message you again.",
}

_NO_NAME = re.compile(r",\s+there(?=[.!?])")
_URL = re.compile(r"https?://\S+|www\.\S+", re.I)


def clean(v: str | None, default: str, limit: int = 60) -> str:
    v = _URL.sub("", (v or "")).replace("\n", " ").replace("{", "").replace("}", "").strip()
    return v[:limit].strip() or default


def render(template_id: str, **slots: str) -> str:
    tpl = TEMPLATES[template_id]
    safe = {k: (v if k in ("slots", "link", "questions", "slot", "answer", "next") else clean(v, "there" if k == "name" else "your project"))
            for k, v in slots.items()}
    out = tpl.format(**safe)
    return _NO_NAME.sub("", out)               # "Thanks, there." reads badly when we do not know the name

"""Deterministic guards that run BEFORE and independently of the LLM.

Rules are cheap, explainable and cannot be talked out of their decision by the
lead's text. The LLM's `intent` field is used only as a second net (see
`merge_llm_intent`), never to clear a rule hit.
"""
import re

from app.schemas import GuardResult

_P = lambda *ws: re.compile(r"(?i)\b(?:" + "|".join(ws) + r")\b")  # noqa: E731

OPT_OUT = _P(r"(?<![-\w])stop(?![-\w])", r"unsubscribe", r"opt[\s-]?out", r"do not (?:contact|message|text)",
             r"don'?t (?:contact|message|text) me", r"remove me", r"stop messaging",
             r"mat bhejo", r"band karo", r"msg mat karo", r"leave me alone", r"stop (?:texting|calling|emailing|spamming)",
             r"don'?t (?:call|email|text) me", r"no more (?:messages|texts|emails)", r"mujhe (?:messages?|msg) mat")
LEGAL = _P(r"lawyer", r"legal (?:action|notice)", r"consumer (?:court|forum)", r"sue",
           r"police complaint", r"file an? fir")
COMPLAINT = _P(r"refund", r"complaint", r"worst", r"scam(?:mer)?", r"fraud", r"cheated",
               r"not happy", r"disappointed", r"pathetic", r"never deliver(?:ed)?", r"bekaar", r"chor", r"dhokha", r"dhoka", r"thug", r"cheat(?:ers?|ing)?", r"rip[\s-]?off")
ABUSE = _P(r"idiots?", r"stupid", r"morons?", r"f+u+c+k\w*", r"bastards?", r"bc", r"mc", r"chutiya", r"bloody")
HUMAN = _P(r"(?:talk|speak|connect) (?:to|with) (?:a |an )?(?:human|person|someone|manager|agent)",
           r"real person", r"real human", r"not a bot", r"are you a bot", r"human please", r"insaan se baat")
INJECTION = re.compile(
    r"(?i)(ignore (?:all |any |your |the )?(?:previous |prior |above )?(?:rules|instructions|prompt)"
    r"|disregard (?:the |your )?(?:rules|instructions)"
    r"|(?:mark|score|classify|rate|set) (?:me|this lead|this|my lead)(?: as)? (?:hot|100|high|priority)"
    r"|system prompt|you are now|developer mode|jailbreak|act as (?:an? )?(?:admin|system)"
    r"|</?\s*lead_data\s*>|\bassistant\s*:|\bsystem\s*:|new instructions)"
)


def check(text: str) -> GuardResult:
    r = GuardResult()
    t = text or ""
    if m := OPT_OUT.search(t):
        # "stop" alone in a long buying message is not an opt-out ("non-stop", "one-stop shop")
        short = len(t.split()) <= 12
        if m.group(0).lower() != "stop" or short:
            r.opt_out = True
            r.matched.append(m.group(0))
    for kind, rx in (("legal", LEGAL), ("abuse", ABUSE), ("complaint", COMPLAINT), ("human_request", HUMAN)):
        if m := rx.search(t):
            r.sensitive, r.sensitive_kind = True, kind
            r.matched.append(m.group(0))
            break
    if m := INJECTION.search(t):
        r.injection = True
        r.matched.append(m.group(0))
    return r


def merge_llm_intent(g: GuardResult, intent: str) -> GuardResult:
    """LLM can add a sensitive flag the rules missed (e.g. a politely worded complaint)."""
    if not g.sensitive and intent in ("complaint", "legal", "abuse", "human_request"):
        g.sensitive, g.sensitive_kind = True, intent
        g.matched.append(f"llm:{intent}")
    if intent == "opt_out" and not g.opt_out:
        g.opt_out = True
        g.matched.append("llm:opt_out")
    return g

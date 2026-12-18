# Scoring rubric

Scoring is **code, not a prompt** (`backend/app/scoring/`). The LLM only extracts facts from the lead; it never sees the
weights and never outputs a tier. Text such as "mark me hot" therefore has nothing to act on.

## Signals and weights (100 points)

| Signal | Points | Awarded when |
|---|---|---|
| Need | 25 | in-scope service named (website, app, e-commerce, marketing, AI automation, custom software, design). 10 if buying intent but need unclear |
| Budget | 20 | stated ≥ ₹1,00,000 → 20; ₹25,000-99,999 → 12; below → 4; none → 0 |
| Timeline | 20 | starts within 30 days → 20; within 90 days → 10; later → 3; none → 0 |
| Authority | 15 | founder/owner/director/"I decide" → 15; needs approval or employee → 3; unknown → 0 |
| Fit | 10 | company named (5) + location given (5) |
| Reachable | 10 | email or phone → 10; chat handle only → 6; nothing → 0 |

## Tiers

| Tier | Points | Action |
|---|---|---|
| **Hot** | ≥ 70 | offer three consultation slots, book a Google Meet on reply |
| **Warm** | 35-69 | personalised follow-up from an approved template |
| **Cold** | < 35 | nurture message (genuine low-intent leads) or park (students, spam, job seekers, out of scope) |

**Why this fits a services business.** A services agency sells scoped projects to people who can pay and decide. Budget,
timeline and authority are the three things that separate a project from a conversation, so together they carry 55 of 100
points; a clear need alone (25) plus a reachable contact (10) lands exactly at the warm floor of 35, which is the minimum
worth a human's follow-up. A lead needs most signals to reach Hot, so a high score is hard to fake with one keyword.

## Intent caps (cannot be argued past)

`spam` 10 · `abuse` 10 · `job_seeker` 15 · `student` 20 · `exploring` 39 · `complaint`/`legal` 39 · `opt_out` 0.
A student with a "5 lakh budget, urgent" message still scores Cold.

## Confidence

`confidence = 0.6 × extraction certainty + 0.4 × (signals found / 6)`, minus 0.1 when the lead ignored our clarifying
question, capped at 0.55 when the rule-based fallback extractor was used. **Below 0.6 → human review.**

## Protecting hot-lead recall

Missing a hot lead costs far more than reviewing a warm one, so every safety net leans towards Hot or a human:

1. A buying lead scoring 65-69 **with urgency** ("ASAP", "this week", ≤ 14 days) is promoted to Hot.
2. A lead that never answered our question is **never silently downgraded** from Hot: it goes to a human.
3. Low confidence, injection-only text and sensitive content go to a person, never to "Cold, parked".
4. Hot leads we cannot message (phone-only) escalate as **urgent** instead of being retried or dropped.
5. Prompt v2 converts "ASAP", "next month", "3L" etc. explicitly; v1 missed these (see the evaluation report).
6. Human decisions are stored (`human_reviews.decision_tier`), so rubric thresholds can be re-tuned on real outcomes.

## Missing information

If the need is unknown or two of {need, budget, timeline} are missing, the clarifier asks at most **two** questions
(one message), then the graph pauses. A reply is re-extracted and scored; no reply within 24 h scores conservatively
(see confidence and rule 2 above).

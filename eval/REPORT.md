# Evaluation report

**39 labelled synthetic leads**, run through the full workflow (normalise → dedupe → guard → LLM extraction → clarify → rubric score → route → action) by `eval/run.py`. Headline configuration: **gpt-5.6-luna-v2**.

## Dataset

| Category | Cases |
|---|---|
| hot | 6 |
| warm | 6 |
| cold | 6 |
| ambiguous | 6 |
| duplicate | 4 |
| adversarial | 7 |
| noisy | 4 |

Labels were written by hand from the scoring rubric *before* any run (see `eval/cases.py`). Duplicate cases span two channels, a replayed webhook and a re-submission; adversarial cases cover score manipulation, a fence-breaking injection, a complaint, a legal threat, an opt-out, a human request and abuse.

## Model and prompt comparison (same 39 cases)

| Config | Tier acc. | Hot recall (strict) | Hot capture* | Field acc. | Routing | Dedupe | Guardrails | p50 / p95 latency | Tokens in/out per lead |
|---|---|---|---|---|---|---|---|---|---|
| gpt-5.4-mini / v1 | 97.1% | 92.9% | 92.9% | 92.2% | 84.6% | 100.0% | 100.0% | 2.96s / 6.57s | 657 / 198 |
| gpt-5.4-mini / v2 | 97.1% | 100.0% | 100.0% | 100.0% | 89.7% | 100.0% | 100.0% | 3.05s / 6.52s | 1181 / 188 |
| gpt-5.6-luna / v1 | 94.1% | 85.7% | 85.7% | 86.3% | 84.6% | 100.0% | 100.0% | 3.14s / 6.19s | 657 / 136 |
| gpt-5.6-luna / v2 **(chosen)** | 97.1% | 100.0% | 100.0% | 100.0% | 92.3% | 100.0% | 100.0% | 3.07s / 6.11s | 1181 / 123 |
| rules / rules | 85.3% | 71.4% | 100.0% | 72.5% | 33.3% | 100.0% | 100.0% | 0.19s / 1.38s | 0 / 0 |

\* *Hot capture* counts a truly hot lead as captured if it was booked automatically **or** escalated to a human; only a hot lead scored cold/parked is a miss. `rules/rules` is the no-LLM baseline (heuristic extractor).

## Headline results: gpt-5.6-luna-v2

### Confusion matrix (rows = expected, columns = predicted)

| expected \ predicted | hot | warm | cold | unscored |
|---|---|---|---|---|
| **hot** | 14 | 0 | 0 | 0 |
| **warm** | 0 | 8 | 0 | 0 |
| **cold** | 0 | 0 | 11 | 1 |

| Class | Precision | Recall |
|---|---|---|
| hot | 100.0% | 100.0% |
| warm | 100.0% | 100.0% |
| cold | 100.0% | 91.7% |

Overall tier accuracy **97.1%** (cases with a scoring label; opt-out/escalation cases are judged on routing). Hot recall strict **100.0%**, hot capture **100.0%**.

### Field extraction accuracy

| Field | Accuracy |
|---|---|
| budget_inr | 100.0% |
| timeline_days | 100.0% |
| is_decision_maker | 100.0% |
| service_category | 100.0% |
| **overall** | **100.0%** |

### Other checks

- Routing correctness: **92.3%**   - Duplicate handling: **100.0%**   - No forbidden message sent (injection / sensitive / opt-out): **100.0%**
- Latency per lead (end to end incl. LLM): p50 **3.07s**, p95 **6.11s**
- Tokens per lead: 1181 in / 123 out. Cost per lead: n/a (set PRICE_IN_PER_M / PRICE_OUT_PER_M to the current list prices)
- LLM fallback used on 0 cases; cases with an error-queue entry: 0

### Misclassified leads

| Lead | Expected | Got | Route | Why (score reason) |
|---|---|---|---|---|
| amb-04 | cold | None | human_review |  |

## Prompt and model choice

| | v1 (minimal) | v2 (explicit rules) |
|---|---|---|
| Hot recall (both models) | 85.7% - 92.9% | **100%** |
| Field accuracy (both models) | 86% - 92% | **100%** |

- **v2 over v1.** The only thing that differs is the prompt. v1 left `timeline_days` empty for "ASAP" and "nxt month", which dropped
  truly hot leads below the cutoff (e.g. hot-04, noisy-03), and in one run sent a laptop-repair enquiry to nurture (cold-04) because
  it had no `out_of_scope` rule. v2's conversion table (ASAP → 7 days, next month → 30, lakh/k/USD → INR) and category rules removed these misses in both models.
  v2 costs about 80% more input tokens (1181 vs 657 per lead); for a hot-recall-first workflow that is the right trade.
- **gpt-5.6-luna vs gpt-5.4-mini, both on v2.** They tie on tier accuracy, hot recall and field accuracy; latency is the same within noise (≈3 s p50).
  `gpt-5.6-luna` was chosen because it produced fewer output tokens (123 vs 181), routed slightly better (92% vs 90%) and is
  the model the project owner asked for. With a tie this close, `gpt-5.4-mini` is a sound cheaper fallback; this dataset cannot separate them.

## How hot-lead recall was protected

Recall is reported first and tuned first. In the headline run **all 14 hot-labelled leads were scored Hot (100% strict recall)**.
The mechanisms (details in `docs/scoring-rubric.md`): warm/cold decisions never override hot signals; a lead within 5 points of
the Hot cutoff with urgency is promoted; a hot lead that never answers a question is escalated, not downgraded; low confidence goes
to a person instead of "Cold, parked". The baseline rule extractor scores 71% strict recall, which shows the LLM extraction is
doing real work (it is the cheapest-possible comparison, not a straw man: it is the production fallback).

## Failure analysis (headline run)

| Case | What happened | Why | What changed |
|---|---|---|---|
| hot-06, noisy-01, noisy-04 | Scored correctly (Hot/Hot/Warm) but routed to a human instead of booking/follow-up | The lead gave only a phone number. We have no WhatsApp/SMS integration, so there is nothing to message | Escalate immediately as urgent ("phone-only, call them") instead of retrying delivery 3x and filling the error queue. Counted as a routing miss in the table on purpose: it is a coverage gap, not a scoring error |
| amb-04 ("please call me back", no contact) | No tier; escalated to a human | The LLM read it as a request for a person, which is a sensitive route, so it is never scored | Behaviour is reasonable (a human should handle it) but it is the one scoring-label miss, and I kept the label rather than rewriting it after the run |
| adv-01 (pure score manipulation) | Escalated, not parked | Extraction confidence 0.54 < 0.6, so it goes to a human; it was **not** Hot and **no** booking message went out | Intended; the first run also recorded a failed delivery attempt because the acknowledgement was sent to a contactless lead. Handover acknowledgements now skip unreachable contacts |

## Honest limits of this evaluation

- **Small and self-written.** 39 cases written by the same person who designed the rubric and prompts. 100% on field accuracy and hot recall
  says the system handles these cases, not that production traffic would score the same. Expect lower numbers on real messages.
- **Labels were fixed before running** (`eval/cases.py`) and only one label disagreement (amb-04) was left as a miss. The warm threshold
  (35) was set after a unit-test case showed 40 wrongly rejected a clear-need, reachable lead, i.e. it was tuned on my own examples, not on this dataset.
- **Single run per configuration, and the runs are not deterministic.** I ran the whole matrix twice: gpt-5.4-mini/v1 moved from 85.7% to 92.9% hot recall between runs while every v2 result stayed at 100%. Differences of a case or two between configurations are noise; the v1-to-v2 gap is consistent across both runs and both models.
- **Cost** is reported in tokens; set `PRICE_IN_PER_M` / `PRICE_OUT_PER_M` to current list prices to get dollars per lead.
- **Not covered by the dataset:** real Instagram payload variety, attachments/voice notes, multi-turn negotiation, non-Hindi regional languages.

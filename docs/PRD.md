# Mini PRD: Leadflow

## Problem
A small technology-services business gets enquiries from Instagram and its website. A person reads every message, scores it
by feel, copies details into a sheet and decides whom to chase. It is slow, inconsistent, and hot leads go cold.

## Users
- **Sales owner / consultant**: wants a short list of hot leads with a booked meeting, and urgent escalations.
- **Ops / reviewer**: clears the human-review inbox and corrects the AI.
- **Lead**: expects a fast, honest, human-sounding reply and a way out.

## What is automated vs handed to humans
| Automated | Handed to a person (immediately) |
|---|---|
| Capture and normalise from Instagram/website/Telegram | Complaints, refund demands, legal threats, abuse |
| De-duplicate across channels, idempotent webhooks | Anyone asking for a human |
| Extract facts, ask ≤ 2 clarifying questions | Confidence < 0.6 (vague, emoji-only, no contact) |
| Score Hot/Warm/Cold with reason and confidence | Hot lead that never replied to a question |
| Hot: offer slots, book Google Meet | Hot/warm lead with only a phone number (call them) |
| Warm: templated follow-up; Cold: nurture or park | Delivery or booking failures on a hot lead |
| Opt-out handling, rate limit, audit log | Reviewing the AI's tier (feeds the rubric) |

## Success metrics
| Metric | Target | Measured by |
|---|---|---|
| Speed-to-lead (webhook to first response) | < 1 min (p50 3 s in eval incl. LLM) | `audit_log` timestamps |
| Hot-lead capture rate | ≥ 95% hot leads booked or escalated | eval harness, human outcomes |
| Hot-lead recall (strict) | ≥ 90% | confusion matrix |
| Handover acceptance rate | ≥ 80% of escalations accepted by humans | `human_reviews.decision_tier` vs AI tier |
| False-hot rate | < 15% | precision of Hot |
| Opt-out compliance | 100%, zero messages after opt-out | outbox audit |
| Cost per lead | < ₹2 | tokens × list price (eval report) |

## Risks and mitigations
| Risk | Mitigation |
|---|---|
| Prompt injection / score gaming | Score is computed in code from extracted facts; guard + fence; adversarial cases in eval |
| Hallucinated promises | No free-text generation to leads; approved templates only |
| Missed hot leads | Asymmetric thresholds, near-hot promotion, human routing, recall reported first |
| Privacy | Contact data masked in logs/audit/API, synthetic data only, opt-out, minimal fields |
| LLM outage / bad JSON | Repair, retries, rule-based fallback, error queue |
| Instagram API access needs Meta approval | Webhooks use Meta's real payload shape; simulator replays them |
| Rubric drift | Human decisions stored for periodic re-tuning |

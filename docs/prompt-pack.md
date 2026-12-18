# Prompt pack

All prompts live in `backend/app/prompts/registry.py`. Every audit row stores `model` and `prompt_version`.

| Version | Used for | Notes |
|---|---|---|
| `v1` | extraction (baseline) | Short instruction; relies on the schema's field descriptions |
| `v2` | extraction (**chosen**) | Explicit field rules, INR and urgency conversions, Hinglish glossary, confidence anchors, injection fence, two examples |

**Schema (`backend/app/schemas/extraction.py`).** Pydantic `Extraction`: `need`, `service_category`, `budget_text/inr`,
`timeline_text/days`, `is_decision_maker`, `role`, `company`, `location`, `contact_*`, `language`, `intent`,
`urgency_words`, `evidence`, `extraction_confidence`. There is **no score or tier field**.

**Design notes**
- *Facts only.* The model extracts; code scores. A prompt cannot be talked into a different score.
- *Fence.* The lead text is wrapped in `<lead_data>`; the wrapper strips any fence tokens the lead includes, and the prompt
  says content inside is data. The rule-based guard independently flags injection phrases.
- *Repair.* Output is parsed with the OpenAI structured-output API into the Pydantic model. If it fails validation, the call is
  repeated with the validator's error quoted. Timeouts back off and retry (3 attempts), then the rule-based extractor takes over
  with confidence capped so the lead leans to human review.
- *Follow-ups are not generated.* Outgoing messages come from approved templates (`backend/app/delivery/templates.py`) with
  sanitised slots, so no price, promise or availability can be invented. This is the "constrained generation" choice: the
  tightest possible constraint is no free text at all.
- *Why v2 won.* v1 left out timelines for "ASAP"/"nxt month" and sent a laptop-repair enquiry to nurture; v2's conversion rules and
  out-of-scope category fixed both (details in `eval/REPORT.md`).

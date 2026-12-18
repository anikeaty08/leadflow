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

## Reply agent (tool calling)

`backend/app/llm/reply.py`. After an offer, the lead's reply is read by the model, which must call tools: `book_slot(slot_number)`,
`book_time(start_iso_ist)`, `answer_faq(faq_id)`, `decline()`, `stop_contacting()`, `hand_to_human(kind)`. The model gets the current time, the offered
slots and the list of approved FAQ topics; it never writes text to the lead. Code validates every argument (slot in range, parseable time, known FAQ id), checks
proposed times against working hours, and sends only templated or approved-FAQ text. Deterministic guards (opt-out, sensitive, injection) run first and win.
If the model fails, a small rule-based reader takes over. Approved FAQ answers live in `backend/app/knowledge/faq.py`.

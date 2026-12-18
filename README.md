# Leadflow: agentic lead automation

Capture → Qualify → Store → Score → Act, with a clear point where a person takes over.
Built for the Prewise AI Engineer assignment.

**Live demo:** https://leadflow.anikeaty08.tech (open **Live demo** and chat as a lead)
**Telegram:** message @thaww08_bot, a real bot that replies from the deployed server.

![Architecture](docs/architecture.png)

## What it does

| Step | How |
|---|---|
| Capture | Instagram-style, website-form and Telegram payloads arrive on signed webhooks and are normalised to one `LeadIn` schema. Replays are ignored (idempotency receipts). |
| Qualify | An LLM extracts need, budget, timeline, decision-maker, company, location and contact into a Pydantic schema, with repair, retry and a rule-based fallback. If something critical is missing the agent asks one or two clarifying questions and pauses (LangGraph `interrupt`); if nobody answers within 24h the lead is scored conservatively. |
| Store | Postgres (RDS in production, SQLite locally). One lead per person: dedupe by email, E.164 phone, Instagram handle or Telegram chat id. Status machine enforced in code. Activity history and audit log on every step. |
| Score | A deterministic rubric in code (`docs/scoring-rubric.md`). The model never outputs a score, so "mark me hot" has nothing to change. |
| Act | Hot: offer Google Meet slots, then run the booking conversation. Warm: personalised follow-up. Cold: nurture or park. Low confidence or sensitive: human review. |

**Conversation after an offer.** The lead can reply in any wording or language. A model reads the reply and *calls tools*
(`book_slot`, `book_time`, `answer_faq`, `decline`, `stop_contacting`, `hand_to_human`); code executes and validates them. A proposed time is booked only
if it is inside working hours (weekdays 10:00-18:00 IST, at least 12h notice); otherwise valid slots are re-offered. Questions are answered only from an approved FAQ
(`backend/app/knowledge/faq.py`); anything else goes to a person.

## Why this stack

| Choice | Reason |
|---|---|
| **LangGraph** | The flow has real control structure: a supervisor routing to action agents, a pause/resume for clarifying questions, checkpoints per lead. |
| **OpenAI `gpt-5.6-luna`** (compared with `gpt-5.4-mini`) | Structured outputs and tool calling; evaluated on the same 39 leads (see the report). |
| **FastAPI + Pydantic** | Typed webhooks, schema-validated LLM output, SSE for the live view. |
| **Postgres on AWS RDS** | Real relational integrity for dedupe and the status machine; SQLite for local runs. |
| **Next.js + GSAP** | Dashboard, pipeline board, review inbox and the live chat demo, monochrome. |
| **Telegram for delivery** | A real channel with no business approval. Instagram and email are simulated (logged). Google Meet booking is simulated unless OAuth credentials are set. |

## Run it locally

```bash
cp .env.example .env              # add OPENAI_API_KEY (and TELEGRAM_BOT_TOKEN for the real bot)
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000        # API + Telegram poller + no-reply sweep
cd ../frontend && npm install && npm run dev      # http://localhost:3000
```

Without `OPENAI_API_KEY` (or with `LLM_MODE=off`) everything runs on the rule-based extractor, which is how the tests run.

```bash
cd backend && python -m pytest -q                 # 61 tests, no network
# from the repo root (uses the backend venv)
python eval/run.py --model gpt-5.6-luna --prompt v2 --out eval/runs/luna-v2.json
python eval/run.py --offline --out eval/runs/rules.json     # rule extractor only, no API calls
python eval/report.py --headline gpt-5.6-luna-v2             # rebuilds eval/REPORT.md and eval/results/ from eval/runs/
```

## Evaluation

39 hand-labelled synthetic leads (hot, warm, cold, ambiguous, duplicates, adversarial, noisy) run through the full workflow.
Headline (`gpt-5.6-luna` / prompt `v2`): tier accuracy 97.1%, **hot-lead recall 100%**, field accuracy 100%, dedupe 100%, guardrails 100%,
p50 latency 3.1s. Prompt `v1` missed hot leads (85.7-92.9% recall); the rule-only baseline reaches 71.4%. Full tables, confusion matrix and
failure analysis: [`eval/REPORT.md`](eval/REPORT.md), [`eval/analysis.md`](eval/analysis.md).
Reply understanding was probed separately on 28 messy replies (English, Hinglish, relative dates): 28/28.

How hot-lead recall is protected: a hot-ish lead with urgency is promoted rather than left warm; a hot lead with no reply goes to a person, not to nurture;
low confidence goes to a person; the model's own intent can only *add* a sensitive flag, never clear a rule hit.

## Assumptions (the brief leaves these open)

- Tiers: Hot ≥ 70, Warm ≥ 35, Cold below, with caps for out-of-scope intent. Weights: need 25, budget 20, timeline 20, authority 15, fit 10, reachable 10.
- At most **3 automated outreach messages** per lead; replies to what the lead said are not counted. Opted-out contacts are never messaged.
- Ask at most **two** clarifying questions, once. No reply in **24h** → score conservatively (a sweep runs every 10 minutes).
- An unanswered meeting offer after 24h goes to a person.
- Consultation hours: weekdays 10:00-18:00 IST, 30 minutes, 12h minimum notice, 21 days ahead.
- Follow-ups are template-only. This is the "constrained generation" choice: no free text to leads, so no invented price, promise or availability.
- A phone-only lead cannot be messaged, so a hot one goes straight to a person to call.
- Data is synthetic; contact details are masked in logs, the audit log and the API.

## Guardrails

Prompt injection (rules before the model, plus a fence around lead text) · opt-out honoured on the latest message in any state · complaints, legal threats,
abuse and requests for a human routed to a person before any model call · approved templates and an approved FAQ only · max-message cap · HMAC webhook
verification · public demo endpoint rate limited · no secrets in code (environment variables only).

## Reliability

LLM timeout or malformed output → repair prompt, backoff, then rule fallback with capped confidence · CRM or delivery failure → retries, then the error queue
(visible in the API) · every step writes an audit row with input, model output, decision, action, model and prompt version.

## Deploy (AWS, ap-southeast-2)

`deploy/aws-up.sh` creates one `t3.micro` and one single-AZ `db.t4g.micro` Postgres in the default VPC (no load balancer, no NAT).
`deploy/remote-setup.sh` installs the API and web app as systemd services behind Caddy (automatic HTTPS). `deploy/aws-down.sh` deletes everything.
Roughly US$30-35 a month if left running.

## Repository map

```
backend/app/   api/ channels/ crm/ guards/ llm/ scoring/ graph/ delivery/ booking/ knowledge/ prompts/ scheduler.py
backend/tests/ 61 tests (core, extraction, scoring, outreach, graph end to end, API, scheduler, Telegram)
eval/          cases.py (dataset) run.py metrics.py report.py REPORT.md analysis.md results/
frontend/      Next.js app (landing, live demo chat, dashboard, leads, pipeline, review, evaluation)
docs/          architecture.png scoring-rubric.md prompt-pack.md PRD.md reflection.md demo-video-script.md
deploy/        aws-up.sh aws-down.sh remote-setup.sh
```

## AI-assistant disclosure

This project was built with Claude Code as a pair-programmer: it wrote most of the code and docs from my direction, and I reviewed, ran and tested
the result (unit tests, the evaluation harness, live runs on AWS and Telegram). The design decisions above (code scores, model extracts; templates not free text;
tool-calling reply agent with code-side validation) are ones I can explain and defend.

## Limitations

See [`docs/reflection.md`](docs/reflection.md).

# Reflection

**What works.** The core promise holds: the model reads messy input (typos, Hinglish, relative dates) and code makes every decision that matters. On 39 labelled
leads the chosen setup scored every hot lead hot, and 28 of 28 messy replies were understood. Opt-out, complaints and prompt injection are handled before the model.

**Limitations, stated plainly**
- The dataset is small and written by me, so the numbers are a regression suite, not a forecast. Runs are not perfectly repeatable (the model is non-deterministic).
- Instagram is simulated (Meta business approval is needed) and email is logged. Only Telegram is real. Google Meet booking is simulated unless OAuth credentials are set, so a "booked" meeting has no real calendar link in the hosted demo.
- Safety guards are regex first. They are fast and cannot be argued with, but they have blind spots (I found and fixed "leave me alone" and a Hinglish insult late). The reply agent's model can also opt a lead out or escalate, which covers phrasings the rules miss, but a first-message sensitive phrasing the rules do not know still relies on the model's intent flag.
- Working hours are a fixed rule, not a real calendar, so two leads can be booked into the same slot until a real calendar check is added.
- The demo app has no login and a rate limit only; it is meant for synthetic data.

**Cost and latency.** About 1.2k input and 0.13k output tokens and ~3s (p50) per extraction; a reply costs one short tool-calling request. Cost per lead is reported as n/a because I did not hard-code prices; set `PRICE_IN_PER_M` and `PRICE_OUT_PER_M`. Hosting is roughly US$30-35 a month (one small server and one single-AZ database).

**What I would do next**
1. Check a real calendar (Google or Cal.com) before offering or confirming a slot.
2. Use human decisions from the review inbox to recalibrate the rubric weights (the data is already stored).
3. Add tracing (Langfuse) and a larger, partly real, labelled set including more Indian-language messages.
4. Real Instagram and WhatsApp once the business accounts are approved.
5. Real accounts and per-user access for the dashboard.

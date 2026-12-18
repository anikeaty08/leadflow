"""Run the full workflow on the labelled dataset and store raw per-case results.

    python eval/run.py --model gpt-5.6-luna --prompt v2 --out eval/runs/luna-v2.json
    python eval/run.py --offline --out eval/runs/rules.json     # rule extractor only, no API calls

Each run uses its own throw-away SQLite database, so runs never contaminate each other.
"""
import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gpt-5.6-luna")
    ap.add_argument("--prompt", default="v2")
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="leadflow-eval-"))
    os.environ.update(LLM_MODEL=a.model, PROMPT_VERSION=a.prompt, DATABASE_URL=f"sqlite:///{tmp/'eval.db'}",
                      DELIVERY_MODE="log", LLM_MODE="off" if a.offline else "on")
    sys.path.insert(0, str(ROOT / "backend"))
    from sqlalchemy import select

    from app.channels import from_instagram, from_website
    from app.crm.db import init_db, session
    from app.crm.ingest import ingest
    from app.crm.models import AuditLog, ErrorItem, Lead, OutboxMessage
    from app.graph import runner

    init_db()
    cases = [json.loads(l) for l in (ROOT / "eval" / "dataset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.limit:
        cases = cases[:a.limit]
    results = []
    for c in cases:
        t0 = time.perf_counter()
        lead_ids: list[str] = []
        outcomes: list[str] = []

        def push(leads):
            for lead in leads:
                lid, outcome = ingest(lead)
                outcomes.append(outcome)
                if lid and lid not in lead_ids:
                    lead_ids.append(lid)
                if outcome != "duplicate_webhook":
                    runner.process(lid)

        for m in c["messages"]:
            push(from_instagram(m["payload"]) if m["source"] == "instagram" else [from_website(m["payload"])])
        paused = bool(lead_ids) and runner.is_waiting(lead_ids[0])
        if paused and c.get("reply"):
            first = c["messages"][0]["payload"]
            push([from_website({"submission_id": f"{c['id']}-reply", "message": c["reply"], "name": first.get("name"),
                                "email": first.get("email") or "clar@ify.in"})])
        elif paused:
            runner.clarification_timeout(lead_ids[0])
        wall = time.perf_counter() - t0
        with session() as s:
            lead = s.get(Lead, lead_ids[0]) if lead_ids else None
            audits = list(s.scalars(select(AuditLog).where(AuditLog.lead_id.in_(lead_ids)))) if lead_ids else []
            sent = [o.template_id for o in s.scalars(select(OutboxMessage).where(
                OutboxMessage.lead_id.in_(lead_ids), OutboxMessage.status == "sent"))] if lead_ids else []
            errs = s.scalars(select(ErrorItem).where(ErrorItem.lead_id.in_(lead_ids))).all() if lead_ids else []
            results.append({
                "id": c["id"], "category": c["category"], "paused_for_clarification": paused,
                "leads_created": len(lead_ids), "outcomes": outcomes, "sent": sent, "wall_s": round(wall, 2),
                "tokens_in": sum(x.tokens_in or 0 for x in audits), "tokens_out": sum(x.tokens_out or 0 for x in audits),
                "llm_calls": sum(1 for x in audits if x.node == "qualify"),
                "fallback_used": any(x.action == "fallback" for x in audits), "errors": [e.stage for e in errs],
                "lead": None if not lead else {"tier": lead.tier, "points": lead.points, "confidence": lead.confidence,
                                               "status": lead.status, "route": lead.route, "extraction": lead.extraction,
                                               "flags": lead.flags, "reason": lead.reason},
            })
        r = results[-1]
        print(f"{c['id']:9} {str((r['lead'] or {}).get('tier')):5} {str((r['lead'] or {}).get('route')):13} {wall:5.1f}s", flush=True)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"model": "rules" if a.offline else a.model, "prompt": "rules" if a.offline else a.prompt,
                               "results": results}, indent=1, default=str), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()

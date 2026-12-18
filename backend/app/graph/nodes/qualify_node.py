"""Qualifier agent: schema-validated LLM extraction (facts only)."""
from app.crm.activity import audit, lead_text, push_error, transition
from app.crm.db import session
from app.crm.models import Lead
from app.graph.nodes.common import load
from app.guards import guard
from app.llm.extract import extract
from app.schemas import GuardResult, Status


def qualify_node(state):
    lid = state["lead_id"]
    lead, _ = load(lid)
    with session() as s:
        text = lead_text(s, lid)
        row = s.get(Lead, lid)
        transition(s, row, Status.qualifying, "extracting facts")
        channel = ",".join(row.sources or [])
    run = extract(text, channel)
    g = guard.merge_llm_intent(GuardResult(**state.get("guard", {})), run.data.intent)
    if run.fallback and run.errors:
        push_error(lid, "extraction", run.errors[-1], {"attempts": run.attempts})
    with session() as s:
        row = s.get(Lead, lid)
        row.extraction = run.data.model_dump()
        audit(s, lid, "qualify", input={"text": text}, output=run.data.model_dump(),
              decision=f"intent={run.data.intent}", action="fallback" if run.fallback else "llm",
              model=run.model, prompt_version=run.prompt_version, latency_ms=run.latency_ms,
              tokens_in=run.tokens_in, tokens_out=run.tokens_out)
    out = {"extraction": run.data.model_dump(), "fallback": run.fallback, "guard": g.model_dump(),
           "trail": [f"qualify({run.model})"]}
    if g.opt_out:
        out["route"] = "opted_out"
    elif g.sensitive:
        out.update(route="human_review", human_reason=f"sensitive: {g.sensitive_kind}")
    return out


def after_qualify(state) -> str:
    return {"opted_out": "opt_out", "human_review": "handover"}.get(state.get("route"), "clarify")

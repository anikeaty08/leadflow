"""Glue used by webhooks and the simulator: ingest -> agent graph, with live events."""
from __future__ import annotations

from app.api import events
from app.crm.ingest import ingest
from app.crm.activity import push_error
from app.graph import runner
from app.schemas import LeadIn


def handle(lead: LeadIn) -> dict:
    lead_id, outcome = ingest(lead)
    events.publish("captured", lead_id, outcome=outcome, source=lead.source.value, ext=lead.external_id)
    if outcome == "duplicate_webhook" or lead_id is None:
        return {"lead_id": lead_id, "outcome": outcome}
    try:
        result = runner.process(lead_id, on_update=lambda node, upd: events.publish(
            "node", lead_id, node=node, trail=(upd or {}).get("trail", []),
            route=(upd or {}).get("route"), score=(upd or {}).get("score")))
    except Exception as e:                                   # never lose the lead: park it in the error queue
        push_error(lead_id, "graph", e)
        events.publish("error", lead_id, error=type(e).__name__)
        return {"lead_id": lead_id, "outcome": outcome, "error": type(e).__name__}
    events.publish("done", lead_id, action=result.get("action"), route=result.get("route"))
    return {"lead_id": lead_id, "outcome": outcome, "action": result.get("action")}

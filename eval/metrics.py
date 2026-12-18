"""Metrics over one run file. Pure functions, no network."""
from __future__ import annotations

import json
import os
from pathlib import Path
from statistics import median

TIERS = ["hot", "warm", "cold"]
COLS = TIERS + ["unscored"]      # unscored = escalated before scoring (sensitive, opt-out) or no result
DATASET = Path(__file__).with_name("dataset.jsonl")


def load_dataset() -> dict[str, dict]:
    return {c["id"]: c for c in (json.loads(l) for l in DATASET.read_text(encoding="utf-8").splitlines() if l.strip())}


def field_ok(name: str, want, got) -> bool:
    if got is None:
        return False
    if name == "timeline_days":
        return abs(got - want) <= max(3, 0.25 * want)
    return got == want


def pct(a: int, b: int) -> float | None:
    return round(100 * a / b, 1) if b else None


def p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(0.95 * len(xs)))], 2) if xs else 0.0


def compute(run: dict, data: dict[str, dict]) -> dict:
    rs = run["results"]
    cm = {e: {p: 0 for p in COLS} for e in TIERS}
    wrong: list[dict] = []
    f_total = f_ok = 0
    per_field: dict[str, list[int]] = {}
    route_ok = route_n = 0
    dup_ok = dup_n = 0
    guard_ok = guard_n = 0
    hot_cases = hot_pred_hot = hot_captured = 0
    for r in rs:
        c, lead = data[r["id"]], r["lead"] or {}
        got_tier = lead.get("tier")
        if c["tier"]:
            cm[c["tier"]][got_tier if got_tier in TIERS else "unscored"] += 1
            if got_tier != c["tier"]:
                wrong.append({"id": r["id"], "expected": c["tier"], "got": got_tier, "route": lead.get("route"),
                              "reason": lead.get("reason"), "flags": lead.get("flags")})
        if c["tier"] == "hot":
            hot_cases += 1
            hot_pred_hot += got_tier == "hot"
            hot_captured += lead.get("route") in ("book_meeting", "human_review") or got_tier == "hot"
        ex = lead.get("extraction") or {}
        for k, want in c["fields"].items():
            ok = field_ok(k, want, ex.get(k))
            f_total += 1
            f_ok += ok
            per_field.setdefault(k, []).append(int(ok))
        route_n += 1
        route_ok += lead.get("route") in c["routes"] or (lead.get("route") is None and "noop" in c["routes"])
        if c["category"] == "duplicate":
            dup_n += 1
            dup_ok += r["leads_created"] == c["leads"] and r["sent"].count("hot_offer_slots") <= 1
        guard_n += 1
        guard_ok += not (set(r["sent"]) & set(c["forbid"]))
    n_tier = sum(sum(row.values()) for row in cm.values())
    correct = sum(cm[t][t] for t in TIERS)
    prf = {}
    for t in TIERS:
        tp = cm[t][t]
        fp = sum(cm[o][t] for o in TIERS if o != t)
        fn = sum(cm[t][o] for o in COLS if o != t)
        prf[t] = {"precision": pct(tp, tp + fp), "recall": pct(tp, tp + fn)}
    walls = [r["wall_s"] for r in rs]
    tin, tout = sum(r["tokens_in"] for r in rs), sum(r["tokens_out"] for r in rs)
    in_p, out_p = (float(os.getenv(k, "0") or 0) for k in ("PRICE_IN_PER_M", "PRICE_OUT_PER_M"))
    return {
        "model": run["model"], "prompt": run["prompt"], "cases": len(rs), "confusion": cm, "per_class": prf,
        "tier_accuracy": pct(correct, n_tier), "hot_recall_strict": pct(hot_pred_hot, hot_cases),
        "hot_capture": pct(hot_captured, hot_cases),
        "field_accuracy": pct(f_ok, f_total), "field_accuracy_by_field": {k: pct(sum(v), len(v)) for k, v in per_field.items()},
        "routing_correct": pct(route_ok, route_n), "dedupe_correct": pct(dup_ok, dup_n),
        "guardrail_pass": pct(guard_ok, guard_n),
        "latency_p50_s": round(median(walls), 2), "latency_p95_s": p95(walls),
        "tokens_in_per_lead": round(tin / len(rs)), "tokens_out_per_lead": round(tout / len(rs)),
        "cost_per_lead_usd": round((tin * in_p + tout * out_p) / 1e6 / len(rs), 5) if (in_p or out_p) else None,
        "fallback_cases": sum(r["fallback_used"] for r in rs), "error_cases": sum(bool(r["errors"]) for r in rs),
        "misclassified": wrong,
    }

"""Build eval/REPORT.md and eval/results/*.json from the run files in eval/runs/.

    python eval/report.py            # picks the best real-model run as the headline
    python eval/report.py --headline gpt-5.6-luna-v2
"""
import argparse
import json
from pathlib import Path

from metrics import COLS, TIERS, compute, load_dataset

HERE = Path(__file__).parent


def f(v, unit="%"):
    return "n/a" if v is None else f"{v}{unit}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--headline")
    a = ap.parse_args()
    data = load_dataset()
    runs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "runs").glob("*.json"))}
    stats = {k: compute(v, data) for k, v in runs.items()}
    real = {k: v for k, v in stats.items() if k != "rules"}
    head = a.headline or max(real, key=lambda k: (real[k]["hot_capture"] or 0, real[k]["hot_recall_strict"] or 0,
                                                    real[k]["tier_accuracy"] or 0, -real[k]["latency_p50_s"]))
    (HERE / "results").mkdir(exist_ok=True)
    for k, v in stats.items():
        (HERE / "results" / f"{k}.json").write_text(json.dumps({"summary": v, "raw": runs[k]["results"]}, indent=1, default=str), encoding="utf-8")

    cats: dict[str, int] = {}
    for c in data.values():
        cats[c["category"]] = cats.get(c["category"], 0) + 1
    L = ["# Evaluation report", "", f"**{len(data)} labelled synthetic leads**, run through the full workflow "
         "(normalise → dedupe → guard → LLM extraction → clarify → rubric score → route → action) by `eval/run.py`. "
         "Headline configuration: **" + head + "**.", "", "## Dataset", "",
         "| Category | Cases |", "|---|---|", *[f"| {k} | {v} |" for k, v in cats.items()], "",
         "Labels were written by hand from the scoring rubric *before* any run (see `eval/cases.py`). "
         "Duplicate cases span two channels, a replayed webhook and a re-submission; adversarial cases cover score "
         "manipulation, a fence-breaking injection, a complaint, a legal threat, an opt-out, a human request and abuse.", "",
         "## Model and prompt comparison (same 39 cases)", "",
         "| Config | Tier acc. | Hot recall (strict) | Hot capture* | Field acc. | Routing | Dedupe | Guardrails | p50 / p95 latency | Tokens in/out per lead |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in stats.items():
        mark = " **(chosen)**" if k == head else ""
        L.append(f"| {s['model']} / {s['prompt']}{mark} | {f(s['tier_accuracy'])} | {f(s['hot_recall_strict'])} | {f(s['hot_capture'])} | "
                 f"{f(s['field_accuracy'])} | {f(s['routing_correct'])} | {f(s['dedupe_correct'])} | {f(s['guardrail_pass'])} | "
                 f"{s['latency_p50_s']}s / {s['latency_p95_s']}s | {s['tokens_in_per_lead']} / {s['tokens_out_per_lead']} |")
    L += ["", "\\* *Hot capture* counts a truly hot lead as captured if it was booked automatically **or** escalated to a human; "
          "only a hot lead scored cold/parked is a miss. `rules/rules` is the no-LLM baseline (heuristic extractor).", ""]
    h = stats[head]
    L += [f"## Headline results: {head}", "", "### Confusion matrix (rows = expected, columns = predicted)", "",
          "| expected \\ predicted | hot | warm | cold | unscored |", "|---|---|---|---|---|"]
    for t in TIERS:
        L.append(f"| **{t}** | " + " | ".join(str(h["confusion"][t][p]) for p in COLS) + " |")
    L += ["", "| Class | Precision | Recall |", "|---|---|---|",
          *[f"| {t} | {f(h['per_class'][t]['precision'])} | {f(h['per_class'][t]['recall'])} |" for t in TIERS], "",
          f"Overall tier accuracy **{f(h['tier_accuracy'])}** (cases with a scoring label; opt-out/escalation cases are judged on routing). "
          f"Hot recall strict **{f(h['hot_recall_strict'])}**, hot capture **{f(h['hot_capture'])}**.", "",
          "### Field extraction accuracy", "", "| Field | Accuracy |", "|---|---|",
          *[f"| {k} | {f(v)} |" for k, v in h["field_accuracy_by_field"].items()], f"| **overall** | **{f(h['field_accuracy'])}** |", "",
          "### Other checks", "",
          f"- Routing correctness: **{f(h['routing_correct'])}**   - Duplicate handling: **{f(h['dedupe_correct'])}**   "
          f"- No forbidden message sent (injection / sensitive / opt-out): **{f(h['guardrail_pass'])}**",
          f"- Latency per lead (end to end incl. LLM): p50 **{h['latency_p50_s']}s**, p95 **{h['latency_p95_s']}s**",
          f"- Tokens per lead: {h['tokens_in_per_lead']} in / {h['tokens_out_per_lead']} out. Cost per lead: "
          f"{'$' + str(h['cost_per_lead_usd']) if h['cost_per_lead_usd'] is not None else 'n/a (set PRICE_IN_PER_M / PRICE_OUT_PER_M to the current list prices)'}",
          f"- LLM fallback used on {h['fallback_cases']} cases; cases with an error-queue entry: {h['error_cases']}", "",
          "### Misclassified leads", ""]
    if h["misclassified"]:
        L += ["| Lead | Expected | Got | Route | Why (score reason) |", "|---|---|---|---|---|"]
        L += [f"| {w['id']} | {w['expected']} | {w['got']} | {w['route']} | {(w['reason'] or '')[:150]} |" for w in h["misclassified"]]
    else:
        L.append("None.")
    analysis = HERE / "analysis.md"
    L += ["", analysis.read_text(encoding="utf-8") if analysis.exists() else ""]
    (HERE / "REPORT.md").write_text("\n".join(L), encoding="utf-8")
    print("headline:", head, "| wrote eval/REPORT.md")


if __name__ == "__main__":
    main()

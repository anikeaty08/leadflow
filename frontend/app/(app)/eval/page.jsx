"use client";
import { useEffect, useState } from "react";
import StatCard from "@/components/StatCard";

const COLS = ["hot", "warm", "cold", "unscored"];
const f = (v) => (v == null ? "n/a" : `${v}%`);

export default function Evaluation() {
  const [d, setD] = useState(null);
  useEffect(() => { fetch("/eval.json").then((r) => r.json()).then(setD); }, []);
  if (!d) return <main className="wrap page"><div className="empty">Loading…</div></main>;
  const h = d.headline, max = Math.max(...Object.values(h.confusion).flatMap((r) => Object.values(r)));
  return (
    <main className="wrap page">
      <div className="eyebrow">Evaluation</div>
      <h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)", margin: ".3rem 0 .6rem" }}>Measured on <span className="serif">{h.cases} messy leads.</span></h1>
      <p className="muted" style={{ maxWidth: 680, marginBottom: "1.4rem" }}>Hand-labelled synthetic leads: hot, warm, cold, ambiguous, duplicates, adversarial and noisy (typos, Hinglish, Devanagari). Run through the full workflow with the real model. Small and self-written, so read it as a regression suite, not a forecast.</p>
      <div className="grid g4">
        <StatCard label="Tier accuracy" value={h.tier_accuracy} suffix="%" hint={`${h.model} / ${h.prompt}`} />
        <StatCard label="Hot-lead recall" value={h.hot_recall_strict} suffix="%" hint="every hot lead scored hot" />
        <StatCard label="Field extraction" value={h.field_accuracy} suffix="%" hint="budget, timeline, authority, category" />
        <StatCard label="Guardrail pass" value={h.guardrail_pass} suffix="%" hint="no message after injection / opt-out" />
      </div>

      <div className="grid g2" style={{ marginTop: "1.1rem", gridTemplateColumns: "1fr 1fr" }}>
        <div className="card">
          <h2 className="sec">Confusion matrix</h2><p className="faint" style={{ fontSize: ".8rem", marginBottom: ".8rem" }}>Rows expected, columns predicted. “Unscored” = escalated to a human before scoring.</p>
          <table>
            <thead><tr><th></th>{COLS.map((c) => <th key={c} style={{ textAlign: "center" }}>{c}</th>)}<th>Recall</th></tr></thead>
            <tbody>{["hot", "warm", "cold"].map((r) => (
              <tr key={r}><td><strong>{r}</strong></td>
                {COLS.map((c) => { const v = h.confusion[r][c]; return <td key={c} style={{ textAlign: "center", fontWeight: 700, background: `rgba(0,0,0,${(0.9 * v) / max})`, color: v / max > 0.45 ? "#fff" : "#000" }}>{v}</td>; })}
                <td className="mono">{f(h.per_class[r].recall)}</td></tr>))}
              <tr><td className="faint">precision</td>{["hot", "warm", "cold"].map((c) => <td key={c} className="mono" style={{ textAlign: "center" }}>{f(h.per_class[c].precision)}</td>)}<td /><td /></tr>
            </tbody>
          </table>
        </div>
        <div className="card">
          <h2 className="sec" style={{ marginBottom: ".8rem" }}>Other checks</h2>
          <table><tbody>
            {[["Routing correctness", f(h.routing_correct)], ["Duplicate handling", f(h.dedupe_correct)], ["Latency p50 / p95", `${h.latency_p50_s}s / ${h.latency_p95_s}s`],
              ["Tokens per lead (in / out)", `${h.tokens_in_per_lead} / ${h.tokens_out_per_lead}`], ["LLM fallback used", `${h.fallback_cases} cases`], ["Errors in queue", `${h.error_cases} cases`]].map(([k, v]) => <tr key={k}><td className="muted">{k}</td><td className="mono" style={{ textAlign: "right" }}>{v}</td></tr>)}
          </tbody></table>
        </div>
      </div>

      <div className="card" style={{ marginTop: "1.1rem" }}>
        <h2 className="sec" style={{ marginBottom: ".8rem" }}>Models and prompts, same 39 cases</h2>
        <table>
          <thead><tr><th>Configuration</th><th>Tier acc.</th><th>Hot recall</th><th>Field acc.</th><th>Routing</th><th>p50 latency</th><th>Tokens in / out</th></tr></thead>
          <tbody>{d.configs.map((c) => { const chosen = c.model === h.model && c.prompt === h.prompt; return (
            <tr key={c.model + c.prompt} style={chosen ? { background: "rgba(0,0,0,.05)" } : {}}>
              <td><strong>{c.model} / {c.prompt}</strong>{chosen && <span className="tier hot" style={{ marginLeft: ".6rem" }}>chosen</span>}</td>
              <td>{f(c.tier_accuracy)}</td><td>{f(c.hot_recall_strict)}</td><td>{f(c.field_accuracy)}</td><td>{f(c.routing_correct)}</td><td>{c.latency_p50_s}s</td><td className="mono">{c.tokens_in_per_lead} / {c.tokens_out_per_lead}</td></tr>); })}</tbody>
        </table>
        <p className="muted" style={{ marginTop: "1rem", fontSize: ".86rem" }}>The v2 prompt closes the hot-lead gap that v1 leaves (timelines like “ASAP” and “next month”). The rule-based baseline shows what the language model adds. Full failure analysis is in <code>eval/REPORT.md</code>.</p>
      </div>
    </main>
  );
}

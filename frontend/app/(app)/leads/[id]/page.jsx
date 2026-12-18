"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import ScoreBars from "@/components/ScoreBars";
import Tier from "@/components/Tier";
import { get } from "@/lib/api";
import { ago, label, nameOf, toMs } from "@/lib/format";

const FIELDS = [["need", "Need"], ["service_category", "Category"], ["budget_inr", "Budget (₹)"], ["timeline_days", "Timeline (days)"], ["is_decision_maker", "Decision-maker"],
  ["company", "Company"], ["location", "Location"], ["language", "Language"], ["intent", "Intent"]];

// One chat thread: what the lead wrote and what we sent, in the order it happened.
const thread = (d) => [
  ...d.messages.map((m, i) => ({ ...m, k: "i" + i, t: toMs(m.at) || 0 })),
  ...d.outbox.map((o, i) => ({ ...o, k: "o" + i, out: true, t: toMs(o.sent_at) || Infinity })),
].sort((x, y) => x.t - y.t);

export default function LeadDetail() {
  const { id } = useParams();
  const [d, setD] = useState(null), [err, setErr] = useState(false);
  useEffect(() => { const load = () => get(`/api/leads/${id}`).then(setD).catch(() => setErr(true)); load(); const t = setInterval(load, 5000); return () => clearInterval(t); }, [id]);
  if (err) return <main className="wrap page"><div className="empty">Lead not found.</div></main>;
  if (!d) return <main className="wrap page"><div className="empty">Loading…</div></main>;
  const ex = d.extraction || {};
  return (
    <main className="wrap page">
      <Link href="/leads" className="muted">← All leads</Link>
      <div style={{ display: "flex", alignItems: "center", gap: "1rem", flexWrap: "wrap", margin: ".8rem 0 1.4rem" }}>
        <h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)" }}>{nameOf(d)}</h1><Tier tier={d.tier} status={d.status} />
        <span className="badge">{label(d.status)}</span>{d.flags?.map((f) => <span key={f} className="badge">{label(f)}</span>)}
      </div>
      <div className="grid g2" style={{ gridTemplateColumns: "1fr 1fr" }}>
        <div className="card">
          <div className="eyebrow">Score</div>
          <div style={{ fontSize: "3.4rem", fontWeight: 700, letterSpacing: "-.05em" }}>{d.points ?? "-"}<span className="faint" style={{ fontSize: "1.2rem" }}> / 100</span>
            {d.confidence != null && <span className="faint" style={{ fontSize: "1rem", marginLeft: "1rem" }}>{Math.round(d.confidence * 100)}% confidence</span>}</div>
          <p className="muted" style={{ margin: ".4rem 0 1.2rem" }}>{d.reason || "Not scored yet."}</p>
          <ScoreBars signals={d.signals} />
        </div>
        <div className="card">
          <div className="eyebrow">Extracted facts</div>
          <table><tbody>{FIELDS.map(([k, l]) => (ex[k] !== undefined && ex[k] !== null && ex[k] !== "" ? <tr key={k}><td className="muted" style={{ width: "40%" }}>{l}</td><td>{String(ex[k])}</td></tr> : null))}</tbody></table>
          <div className="eyebrow" style={{ marginTop: "1.2rem" }}>Contact (masked)</div>
          <p>{d.contact?.email || "-"} · {d.contact?.phone || "-"} · {d.sources?.join(", ")}</p>
        </div>
      </div>
      <div className="grid g2" style={{ marginTop: "1.1rem", gridTemplateColumns: "1fr 1fr" }}>
        <div className="card">
          <div className="eyebrow">Conversation</div>
          <div style={{ display: "flex", flexDirection: "column" }}>
            {thread(d).map((m) => m.out
              ? <div key={m.k} className="bubble out">{m.body}<div style={{ fontSize: ".7rem", opacity: 0.6 }}>{m.template} · {m.channel} · {m.status}</div></div>
              : <div key={m.k} className="bubble in">{m.text}<div className="faint" style={{ fontSize: ".7rem" }}>{m.source} · {m.channel}</div></div>)}
            {!d.messages.length && <div className="empty">No messages.</div>}
          </div>
        </div>
        <div className="card">
          <div className="eyebrow">Activity</div>
          {d.events.map((e, i) => (
            <div key={i} style={{ display: "flex", gap: ".8rem", padding: ".5rem 0", borderBottom: "1px solid var(--l1)", fontSize: ".86rem" }}>
              <span className="dot" style={{ marginTop: 7, opacity: 0.35 }} />
              <span style={{ flex: 1 }}><strong>{label(e.kind)}</strong> <span className="muted">{e.kind === "status" ? `${e.detail.from} → ${e.detail.to}` : e.detail.template || e.detail.reason || e.detail.tier || ""}</span></span>
              <span className="faint">{ago(e.at)}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="card" style={{ marginTop: "1.1rem" }}>
        <div className="eyebrow">Audit log (input, decision, model, prompt version)</div>
        <table>
          <thead><tr><th>Step</th><th>Decision</th><th>Action</th><th>Model</th><th>Prompt</th><th>Latency</th><th>Tokens</th></tr></thead>
          <tbody>{d.audit.map((a, i) => <tr key={i}><td><strong>{a.node}</strong></td><td>{a.decision}</td><td className="muted">{a.action}</td><td className="mono">{a.model || "-"}</td><td className="mono">{a.prompt_version || "-"}</td><td className="mono">{a.latency_ms ? a.latency_ms + " ms" : "-"}</td><td className="mono">{a.tokens_in ? `${a.tokens_in}/${a.tokens_out}` : "-"}</td></tr>)}</tbody>
        </table>
      </div>
    </main>
  );
}

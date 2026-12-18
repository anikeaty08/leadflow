"use client";
import Link from "next/link";
import { useRef, useState } from "react";
import Chat from "@/components/Chat";
import FlowGraph from "@/components/FlowGraph";
import ScoreBars from "@/components/ScoreBars";
import Tier from "@/components/Tier";
import { get, post } from "@/lib/api";
import { SAMPLES } from "@/lib/samples";
import { useStream } from "@/lib/useStream";

export default function Console() {
  const [visited, setVisited] = useState([]), [active, setActive] = useState(null), [final, setFinal] = useState(null);
  const [log, setLog] = useState([]), [result, setResult] = useState(null), [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const [custom, setCustom] = useState({ source: "website", message: "", name: "", email: "" });
  const lead = useRef(null), waiting = useRef(false), who = useRef(null);
  const [reply, setReply] = useState("");

  useStream((e) => {
    if (e.kind === "captured" && waiting.current && !lead.current) { lead.current = e.lead_id; waiting.current = false; }
    if (!lead.current || e.lead_id !== lead.current) return;
    const stamp = (t) => setLog((p) => [...p, t]);
    if (e.kind === "captured") stamp(`captured via ${e.source} (${e.outcome})`);
    if (e.kind === "node") {
      if (e.node === "clarify" && e.trail === undefined) { setActive("clarify"); stamp("clarify: waiting for the lead's reply"); return; }
      setActive(e.node); setVisited((p) => [...new Set([...p, e.node])]);
      stamp(`${e.node}${e.trail?.length ? " → " + e.trail.join(", ") : ""}${e.route ? "  [route: " + e.route + "]" : ""}`);
    }
    if (e.kind === "done" || e.kind === "error") {
      setFinal(e.route || null); setActive(null); setBusy(false);
      stamp(e.kind === "error" ? `error: ${e.error}` : `done (${e.action || "ok"})`);
      get(`/api/leads/${lead.current}`).then(setResult).catch(() => {});
    }
  });

  const send = async (sample) => {
    setErr(""); setVisited([]); setActive(null); setFinal(null); setLog([]); setResult(null); lead.current = null; waiting.current = true; setBusy(true);
    who.current = sample.source === "instagram" ? { ig: sample.payload.entry[0].messaging[0].sender } : { email: sample.payload?.email };
    try { await post("/api/simulate", sample); } catch { setErr("Could not reach the API. Is the backend running?"); setBusy(false); waiting.current = false; }
  };
  const sendReply = async (text) => {
    if (!text.trim() || !lead.current) return;
    setErr(""); setBusy(true); setReply(""); setLog((p) => [...p, `lead replies: "${text.slice(0, 40)}"`]); setVisited([]); setFinal(null);
    const id = who.current || {};
    const body = id.ig
      ? { source: "instagram", payload: { object: "instagram", entry: [{ id: "p", time: Date.now() / 1000, messaging: [{ sender: id.ig, timestamp: Date.now(), message: { mid: "r" + Date.now(), text } }] }] } }
      : { source: "website", payload: { submission_id: "r" + Date.now(), message: text, email: id.email } };
    try { await post("/api/simulate", body); }
    catch { setErr("Could not reach the API. Is the backend running?"); setBusy(false); }
  };
  const sendCustom = () => send({ source: custom.source, payload: custom.source === "instagram"
    ? { object: "instagram", entry: [{ id: "p", time: Date.now() / 1000, messaging: [{ sender: { id: "u1", username: custom.name || "tester" }, timestamp: Date.now(), message: { mid: "c" + Date.now(), text: custom.message } }] }] }
    : { submission_id: "c" + Date.now(), message: custom.message, name: custom.name || undefined, email: custom.email || undefined } });

  return (
    <main className="wrap page">
      <div className="eyebrow">Test console</div>
      <h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)", margin: ".3rem 0 1.4rem" }}>Watch the agents <span className="serif">decide.</span></h1>
      <div className="grid g2" style={{ gridTemplateColumns: "1fr 1.3fr" }}>
        <div className="grid">
          <div className="card">
            <h2 className="sec" style={{ marginBottom: ".8rem" }}>Send a sample lead</h2>
            <div style={{ display: "grid", gap: ".5rem" }}>
              {SAMPLES.map((s) => <button key={s.key} className="btn ghost" style={{ justifyContent: "flex-start" }} disabled={busy} onClick={() => send(s.make())}>{s.label}</button>)}
            </div>
          </div>
          <div className="card">
            <h2 className="sec" style={{ marginBottom: ".8rem" }}>Or write your own</h2>
            <div style={{ display: "grid", gap: ".6rem" }}>
              <select value={custom.source} onChange={(e) => setCustom({ ...custom, source: e.target.value })}><option value="website">Website form</option><option value="instagram">Instagram DM</option></select>
              <textarea rows={3} placeholder="Type the lead's message…" value={custom.message} onChange={(e) => setCustom({ ...custom, message: e.target.value })} />
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: ".6rem" }}><input placeholder="Name" value={custom.name} onChange={(e) => setCustom({ ...custom, name: e.target.value })} /><input placeholder="Email" value={custom.email} onChange={(e) => setCustom({ ...custom, email: e.target.value })} /></div>
              <button className="btn" disabled={busy || !custom.message.trim()} onClick={sendCustom}>Send through the agents</button>
            </div>
          </div>
          <p className="faint" style={{ fontSize: ".8rem" }}>Telegram is live: message the bot and the lead appears on the dashboard with real replies.</p>
        </div>
        <div className="grid" style={{ alignContent: "start" }}>
          <div className="card"><div className="eyebrow">LangGraph, live</div><FlowGraph visited={visited} active={active} finalNode={final === "human_review" ? "handover" : final} />
            {err && <p style={{ marginTop: ".6rem" }}><strong>{err}</strong></p>}</div>
          <div className="card">
            <div className="eyebrow">Execution log</div>
            <div className="mono" style={{ minHeight: 70, marginTop: ".4rem", display: "grid", gap: ".25rem" }}>{log.length ? log.map((l, i) => <div key={i}>› {l}</div>) : <span className="faint">Nothing yet. Pick a sample on the left.</span>}</div>
          </div>
          {result && (
            <div className="card">
              <div style={{ display: "flex", alignItems: "center", gap: ".8rem", flexWrap: "wrap" }}>
                <h2 className="sec">Result</h2><Tier tier={result.tier} status={result.status} /><span className="badge">{result.status.replace(/_/g, " ")}</span>
                {result.flags?.map((f) => <span key={f} className="badge">{f.replace(/_/g, " ")}</span>)}
                <Link href={`/leads/${result.id}`} className="muted" style={{ marginLeft: "auto" }}>Open lead →</Link>
              </div>
              <p className="muted" style={{ margin: ".6rem 0 1rem" }}>{result.reason || "Escalated to a human before scoring."}</p>
              {result.points != null && <ScoreBars signals={result.signals} />}
              <div className="eyebrow" style={{ marginTop: "1.2rem" }}>Conversation</div>
              <div style={{ display: "flex", flexDirection: "column" }}><Chat lead={result} /></div>
              <div style={{ display: "flex", gap: ".5rem", flexWrap: "wrap", margin: ".8rem 0 .5rem" }}>
                {["2", "tue 22 dec 12 pm works?", "how much does it cost?", "STOP"].map((q) => <button key={q} className="chip" disabled={busy} onClick={() => sendReply(q)}>{q}</button>)}
              </div>
              <form onSubmit={(e) => { e.preventDefault(); sendReply(reply); }} style={{ display: "flex", gap: ".5rem" }}>
                <input placeholder="Reply as the lead, or ask a question…" value={reply} onChange={(e) => setReply(e.target.value)} />
                <button className="btn" disabled={busy || !reply.trim()}>Send</button>
              </form>
            </div>
          )}
        </div>
      </div>
    </main>
  );
}

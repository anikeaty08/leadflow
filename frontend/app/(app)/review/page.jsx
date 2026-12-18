"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import gsap from "gsap";
import Chat from "@/components/Chat";
import HumanReply from "@/components/HumanReply";
import Tier from "@/components/Tier";
import { get, post } from "@/lib/api";
import { ago, nameOf } from "@/lib/format";

function Item({ r, onDone }) {
  const [note, setNote] = useState(""), [busy, setBusy] = useState(false), [detail, setDetail] = useState(null);
  const loadDetail = useCallback(() => get(`/api/leads/${r.lead.id}`).then(setDetail).catch(() => {}), [r.lead.id]);
  useEffect(() => { loadDetail(); }, [loadDetail]);
  const decide = async (tier, el) => {
    setBusy(true);
    await post(`/api/reviews/${r.id}/decide`, { tier, note: note || null, decided_by: "reviewer" });
    gsap.to(el.closest(".review"), { opacity: 0, x: 40, height: 0, padding: 0, margin: 0, duration: 0.5, onComplete: onDone });
  };
  const l = r.lead;
  return (
    <div className="card review" style={{ overflow: "hidden" }}>
      <div style={{ display: "flex", gap: ".7rem", alignItems: "center", flexWrap: "wrap" }}>
        <h3 style={{ fontSize: "1.2rem", letterSpacing: "-.02em" }}>{nameOf(l)}</h3>
        {r.priority === "urgent" && <span className="tier hot">urgent</span>}<span className="badge">AI tier: {l.tier || "unscored"}</span>
        <span className="faint" style={{ marginLeft: "auto" }}>{ago(r.created_at)}</span>
      </div>
      <p style={{ margin: ".6rem 0 .2rem" }}><strong>Why it's here:</strong> <span className="muted">{r.reason}</span></p>
      <p className="muted" style={{ fontSize: ".86rem", marginBottom: ".9rem" }}>{l.reason || "Escalated before scoring."} <Link href={`/leads/${l.id}`} style={{ textDecoration: "underline" }}>Open lead</Link></p>
      {detail && <div style={{ display: "flex", flexDirection: "column", maxHeight: 260, overflowY: "auto", marginBottom: ".4rem" }}><Chat lead={detail} /></div>}
      <HumanReply leadId={l.id} onSent={loadDetail} />
      <div className="eyebrow" style={{ margin: "1.1rem 0 .5rem" }}>Record your call on the AI's tier</div>
      <div style={{ display: "flex", gap: ".6rem", flexWrap: "wrap", alignItems: "center" }}>
        <input placeholder="Note (optional)" value={note} onChange={(e) => setNote(e.target.value)} style={{ flex: "1 1 220px" }} />
                {["hot", "warm", "cold"].map((t) => <button key={t} className="btn ghost sm" disabled={busy} onClick={(e) => decide(t, e.currentTarget)}>{t}</button>)}
      </div>
    </div>
  );
}

export default function Review() {
  const [items, setItems] = useState(null);
  const load = useCallback(() => get("/api/reviews").then(setItems).catch(() => setItems([])), []);
  useEffect(() => { load(); const t = setInterval(load, 8000); return () => clearInterval(t); }, [load]);
  return (
    <main className="wrap page">
      <div className="eyebrow">Human review</div>
      <h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)", margin: ".3rem 0 .6rem" }}>Where the agents <span className="serif">hand over.</span></h1>
      <p className="muted" style={{ marginBottom: "1.4rem", maxWidth: 620 }}>Complaints, legal threats, abuse, requests for a person, low-confidence leads and unreachable hot leads land here. Your decision is stored next to the AI's, so the rubric can be tuned on real outcomes.</p>
      <div className="grid">
        {items === null && <div className="empty">Loading…</div>}
        {items?.length === 0 && <div className="card empty">Inbox zero. Nothing needs a human right now.</div>}
        {items?.map((r) => <Item key={r.id} r={r} onDone={load} />)}
      </div>
    </main>
  );
}

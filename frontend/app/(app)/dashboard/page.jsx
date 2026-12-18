"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import LiveFeed from "@/components/LiveFeed";
import { get } from "@/lib/api";
import { ago, nameOf } from "@/lib/format";

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [reviews, setReviews] = useState([]);
  const timer = useRef(null);

  const load = useCallback(() => {
    get("/api/stats").then(setStats).catch(() => {});
    get("/api/reviews").then(setReviews).catch(() => {});
  }, []);
  useEffect(() => { load(); const t = setInterval(load, 10000); return () => clearInterval(t); }, [load]);
  const refresh = () => { clearTimeout(timer.current); timer.current = setTimeout(load, 600); };   // debounce SSE bursts

  const t = stats?.by_tier || {};
  const band = [["Leads", stats?.leads ?? "-"], ["Hot", t.hot ?? 0], ["Warm", t.warm ?? 0], ["Cold", t.cold ?? 0],
    ["Messages sent", stats?.messages_sent ?? 0], ["Awaiting a human", stats?.open_reviews ?? 0]];

  return (
    <main className="wrap page">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "end", flexWrap: "wrap", gap: "1rem", marginBottom: "1.4rem" }}>
        <div><div className="eyebrow">Dashboard</div><h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)", margin: ".3rem 0 0" }}>Today at a <span className="serif">glance.</span></h1></div>
        <Link href="/simulator" className="btn">Send a test lead →</Link>
      </div>

      <section className="band" style={{ marginTop: "2rem" }}>
        {band.map(([k, v]) => <div key={k}><div className="k">{k}</div><div className="v">{v}</div></div>)}
      </section>

      <section className="grid g2" style={{ marginTop: "1.1rem", gridTemplateColumns: "1.7fr 1fr" }}>
        <div className="card" style={{ minHeight: 320 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: ".6rem" }}>
            <h2 className="sec">Live agent activity</h2><Link href="/leads" className="muted">All leads →</Link>
          </div>
          <LiveFeed onEvent={refresh} />
        </div>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: ".6rem" }}>
            <h2 className="sec">Needs a human</h2><Link href="/review" className="muted">Inbox →</Link>
          </div>
          {reviews.length === 0 && <div className="empty">Nothing waiting. 🎉</div>}
          {reviews.slice(0, 5).map((r) => (
            <Link key={r.id} href="/review" style={{ display: "block", padding: ".7rem 0", borderBottom: "1px solid var(--l1)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: ".5rem" }}>
                <strong>{nameOf(r.lead)}</strong>
                {r.priority === "urgent" ? <span className="tier hot">urgent</span> : <span className="faint" style={{ fontSize: ".78rem" }}>{ago(r.created_at)}</span>}
              </div>
              <div className="muted" style={{ fontSize: ".84rem" }}>{r.reason}</div>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}

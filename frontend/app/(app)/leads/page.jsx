"use client";
import { useEffect, useState } from "react";
import LeadsTable from "@/components/LeadsTable";
import { get } from "@/lib/api";
import { label } from "@/lib/format";

const TIERS = ["all", "hot", "warm", "cold"];
const STATUSES = ["all", "qualifying", "follow_up_sent", "meeting_booked", "nurture", "handed_over", "closed", "opted_out"];

export default function Leads() {
  const [tier, setTier] = useState("all"), [status, setStatus] = useState("all"), [leads, setLeads] = useState([]);
  useEffect(() => {
    const q = new URLSearchParams({ limit: "200", ...(tier !== "all" && { tier }), ...(status !== "all" && { status }) });
    const load = () => get(`/api/leads?${q}`).then(setLeads).catch(() => {});
    load(); const t = setInterval(load, 8000); return () => clearInterval(t);
  }, [tier, status]);
  return (
    <main className="wrap page">
      <div className="eyebrow">Leads</div>
      <h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)", margin: ".3rem 0 1.4rem" }}>Every lead, <span className="serif">one record.</span></h1>
      <div className="card">
        <div style={{ display: "flex", gap: "1.4rem", flexWrap: "wrap", marginBottom: "1rem" }}>
          <div style={{ display: "flex", gap: ".4rem", alignItems: "center" }}><span className="eyebrow" style={{ marginRight: ".4rem" }}>Tier</span>{TIERS.map((t) => <button key={t} className={`chip ${tier === t ? "on" : ""}`} onClick={() => setTier(t)}>{t}</button>)}</div>
          <div style={{ display: "flex", gap: ".4rem", alignItems: "center", flexWrap: "wrap" }}><span className="eyebrow" style={{ marginRight: ".4rem" }}>Status</span>{STATUSES.map((s) => <button key={s} className={`chip ${status === s ? "on" : ""}`} onClick={() => setStatus(s)}>{label(s)}</button>)}</div>
        </div>
        <LeadsTable leads={leads} empty="No leads match these filters." />
      </div>
    </main>
  );
}

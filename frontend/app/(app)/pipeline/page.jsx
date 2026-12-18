"use client";
import Link from "next/link";
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import gsap from "gsap";
import { Flip } from "gsap/Flip";
import Tier from "@/components/Tier";
import { get } from "@/lib/api";
import { useStream } from "@/lib/useStream";
import { ago, label, nameOf } from "@/lib/format";

const COLS = ["qualifying", "follow_up_sent", "meeting_booked", "nurture", "handed_over", "closed"];

export default function Pipeline() {
  const [leads, setLeads] = useState([]);
  const root = useRef(null), snap = useRef(null), timer = useRef(null);
  useEffect(() => { gsap.registerPlugin(Flip); }, []);

  const load = useCallback(() => get("/api/leads?limit=300").then((next) => {
    snap.current = root.current ? Flip.getState(root.current.querySelectorAll(".lead-card")) : null;   // remember positions, then re-render
    setLeads(next);
  }).catch(() => {}), []);
  useEffect(() => { load(); const t = setInterval(load, 8000); return () => clearInterval(t); }, [load]);
  useStream(() => { clearTimeout(timer.current); timer.current = setTimeout(load, 700); });

  // cards glide between columns instead of jumping
  useLayoutEffect(() => {
    if (snap.current) Flip.from(snap.current, { duration: 0.7, ease: "power3.inOut", absolute: true, nested: true,
      onEnter: (els) => gsap.fromTo(els, { opacity: 0, scale: 0.9 }, { opacity: 1, scale: 1, duration: 0.5 }), });
    snap.current = null;
  }, [leads]);

  return (
    <main className="wrap page" ref={root}>
      <div className="eyebrow">Pipeline</div>
      <h1 className="display" style={{ fontSize: "clamp(2rem,4vw,3rem)", margin: ".3rem 0 1.4rem" }}>Where every lead <span className="serif">stands.</span></h1>
      <div className="grid" style={{ gridTemplateColumns: "repeat(6, minmax(190px, 1fr))", overflowX: "auto", paddingBottom: ".5rem" }}>
        {COLS.map((c) => {
          const items = leads.filter((l) => (c === "qualifying" ? ["new", "qualifying", "scored"].includes(l.status) : l.status === c));
          return (
            <div key={c} className="col">
              <div style={{ display: "flex", justifyContent: "space-between", padding: ".2rem .3rem" }}><strong style={{ textTransform: "capitalize" }}>{label(c === "qualifying" ? "in progress" : c)}</strong><span className="faint">{items.length}</span></div>
              {items.map((l) => (
                <Link key={l.id} href={`/leads/${l.id}`} className="lead-card" data-flip-id={l.id}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: ".4rem", alignItems: "center" }}><strong style={{ fontSize: ".9rem" }}>{nameOf(l)}</strong><Tier tier={l.tier} /></div>
                  <div className="muted" style={{ fontSize: ".78rem", margin: ".3rem 0", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>{l.reason || (l.status === "handed_over" ? "Escalated to a human" : "Qualifying…")}</div>
                  <div className="faint" style={{ fontSize: ".72rem" }}>{l.sources?.join(" · ")} · {ago(l.updated_at)}</div>
                </Link>
              ))}
              {!items.length && <div className="faint" style={{ textAlign: "center", padding: "1.4rem 0", fontSize: ".8rem" }}>Empty</div>}
            </div>
          );
        })}
      </div>
    </main>
  );
}

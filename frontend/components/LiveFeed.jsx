"use client";
import { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { useStream } from "@/lib/useStream";

const TEXT = {
  captured: (e) => (e.outcome === "duplicate_webhook" ? `Duplicate ${e.source} webhook ignored` : `${e.outcome === "merged" ? "Merged into existing lead" : "New lead"} via ${e.source}`),
  node: (e) => `Agent step: ${e.node}${e.route ? ` → ${e.route.replace("_", " ")}` : ""}`,
  done: (e) => `Finished (${e.action || "done"})${e.route ? `, route ${e.route.replace("_", " ")}` : ""}`,
  error: (e) => `Error: ${e.error}`,
};

/** Live feed of agent activity from the backend's event stream. */
export default function LiveFeed({ onEvent }) {
  const [items, setItems] = useState([]);
  const list = useRef(null);
  useStream((e) => {
    onEvent?.(e);
    if (!TEXT[e.kind]) return;
    setItems((p) => [{ ...e, k: Math.random() }, ...p].slice(0, 9));
  });
  useEffect(() => { const first = list.current?.firstElementChild; if (first) gsap.fromTo(first, { opacity: 0, y: -10 }, { opacity: 1, y: 0, duration: 0.4 }); }, [items[0]?.k]);
  return (
    <div ref={list}>
      {items.length === 0 && <div className="empty">Waiting for activity. Send a test lead from the Test console.</div>}
      {items.map((e) => (
        <div key={e.k} style={{ display: "flex", gap: ".7rem", padding: ".55rem 0", borderBottom: "1px solid var(--l1)", fontSize: ".86rem" }}>
          <span className="dot" style={{ marginTop: 7, opacity: e.kind === "error" ? 1 : 0.35 }} />
          <span style={{ flex: 1 }}>{TEXT[e.kind](e)}</span>
          <span className="mono faint">{new Date(e.t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>
        </div>
      ))}
    </div>
  );
}

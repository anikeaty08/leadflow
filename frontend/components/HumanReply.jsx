"use client";
import { useState } from "react";
import { post } from "@/lib/api";

/** Lets a team member answer the lead directly, on the lead's own channel. */
export default function HumanReply({ leadId, onSent }) {
  const [text, setText] = useState(""), [busy, setBusy] = useState(false), [err, setErr] = useState("");
  const send = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    setBusy(true); setErr("");
    try { await post(`/api/leads/${leadId}/reply`, { text, by: "reviewer" }); setText(""); onSent?.(); }
    catch (x) { setErr(String(x.message).includes("409") ? "Not sent: this lead has opted out." : "Could not send. Try again."); }
    setBusy(false);
  };
  return (
    <form onSubmit={send} style={{ display: "grid", gap: ".5rem", marginTop: ".8rem" }}>
      <div className="eyebrow">Reply as a team member</div>
      <textarea rows={2} value={text} onChange={(e) => setText(e.target.value)} placeholder="Write to the lead. This goes out on their channel, from you." maxLength={1000} />
      {err && <div style={{ fontSize: ".84rem" }}><strong>{err}</strong></div>}
      <div><button className="btn sm" disabled={busy || !text.trim()}>Send reply</button></div>
    </form>
  );
}

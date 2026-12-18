import { thread } from "@/lib/format";

/** The conversation with a lead, in the order it happened. */
export default function Chat({ lead }) {
  const items = thread(lead);
  if (!items.length) return <div className="empty">No messages.</div>;
  return items.map((m) => m.out
    ? <div key={m.k} className="bubble out">{m.body}<div style={{ fontSize: ".7rem", opacity: 0.6 }}>{m.template} · {m.channel} · {m.status}</div></div>
    : <div key={m.k} className="bubble in">{m.text}<div className="faint" style={{ fontSize: ".7rem" }}>{m.source} · {m.channel}</div></div>);
}

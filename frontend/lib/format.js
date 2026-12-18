// The API sends UTC without a zone suffix; without "Z" browsers would read it as local time.
export const toMs = (iso) => (iso ? new Date(/Z$|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z").getTime() : NaN);

export function ago(iso) {
  if (!iso) return "";
  const s = Math.max(0, (Date.now() - toMs(iso)) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}
export const label = (s) => (s || "").replace(/_/g, " ");
export const nameOf = (l) => l.contact?.name || l.contact?.instagram || "Unknown lead";

// One chat thread: what the lead wrote and what we sent, in the order it happened.
export const thread = (d) => [
  ...d.messages.map((m, i) => ({ ...m, k: "i" + i, t: toMs(m.at) || 0 })),
  ...d.outbox.map((o, i) => ({ ...o, k: "o" + i, out: true, t: toMs(o.sent_at) || Infinity })),
].sort((x, y) => x.t - y.t);

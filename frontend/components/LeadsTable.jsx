"use client";
import { useRouter } from "next/navigation";
import Tier from "./Tier";
import { ago, label, nameOf } from "@/lib/format";

export default function LeadsTable({ leads, empty = "No leads yet." }) {
  const router = useRouter();
  if (!leads.length) return <div className="empty">{empty}</div>;
  return (
    <table>
      <thead><tr><th>Lead</th><th>Tier</th><th>Score</th><th>Status</th><th>Source</th><th>Updated</th></tr></thead>
      <tbody>
        {leads.map((l) => (
          <tr key={l.id} className="row" onClick={() => router.push(`/leads/${l.id}`)}>
            <td><div style={{ fontWeight: 600 }}>{nameOf(l)}</div><div className="faint" style={{ fontSize: ".78rem" }}>{l.contact?.email || l.contact?.phone || "no email"}</div></td>
            <td><Tier tier={l.tier} /></td>
            <td className="mono">{l.points ?? "-"}{l.confidence != null && <span className="faint"> · {Math.round(l.confidence * 100)}%</span>}</td>
            <td>{label(l.status)}{l.flags?.length ? <span className="faint"> · {l.flags[0].replace("_", " ")}</span> : null}</td>
            <td className="muted">{l.sources?.join(", ")}</td>
            <td className="faint">{ago(l.updated_at)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

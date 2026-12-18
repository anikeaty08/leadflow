"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { API } from "@/lib/api";

const LINKS = [["/dashboard", "Dashboard"], ["/leads", "Leads"], ["/pipeline", "Pipeline"], ["/review", "Review"], ["/simulator", "Test console"], ["/eval", "Evaluation"]];

export default function AppNav() {
  const path = usePathname();
  const [up, setUp] = useState(null);
  useEffect(() => {
    let live = true;
    const ping = () => fetch(`${API}/health`).then((r) => live && setUp(r.ok)).catch(() => live && setUp(false));
    ping(); const t = setInterval(ping, 8000);
    return () => { live = false; clearInterval(t); };
  }, []);
  const on = (h) => path.startsWith(h);
  return (
    <nav className="nav">
      <Link href="/dashboard" className="brand"><span className="mark">L</span>Lead<span className="serif" style={{ fontSize: "1.25em", marginLeft: -4 }}>flow</span></Link>
      <div className="links">{LINKS.map(([h, t]) => <Link key={h} href={h} className={on(h) ? "on" : ""}>{t}</Link>)}</div>
      <div style={{ display: "flex", gap: ".6rem", alignItems: "center" }}>
        <span className="badge"><span className={`dot ${up ? "live" : ""}`} style={{ opacity: up === false ? 0.25 : 1 }} />{up ? "Agents online" : up === false ? "API offline" : "Connecting"}</span>
        <Link href="/" className="btn ghost sm">Home</Link>
      </div>
    </nav>
  );
}

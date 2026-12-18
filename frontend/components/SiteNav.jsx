import Link from "next/link";

export default function SiteNav() {
  return (
    <nav className="nav">
      <Link href="/" className="brand"><span className="mark">L</span>Lead<span className="serif" style={{ fontSize: "1.25em", marginLeft: -4 }}>flow</span></Link>
      <div className="links"><Link href="/#how">How it works</Link><Link href="/#demo">Demo</Link><Link href="/#safety">Guardrails</Link><Link href="/faq">FAQ</Link></div>
      <Link href="/dashboard" className="btn sm">Open the app</Link>
    </nav>
  );
}

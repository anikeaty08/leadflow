import Link from "next/link";

const REPO = "https://github.com/anikeaty08/leadflow";

export default function Footer() {
  return (
    <footer style={{ borderTop: "1px solid var(--l2)", marginTop: "4rem", padding: "3rem 0 2rem" }}>
      <div className="wrap">
        <div className="grid" style={{ gridTemplateColumns: "1.6fr 1fr 1fr 1fr", gap: "2rem" }}>
          <div>
            <div className="brand"><span className="mark">L</span>Lead<span className="serif" style={{ fontSize: "1.25em", marginLeft: -4 }}>flow</span></div>
            <p className="muted" style={{ maxWidth: 320, marginTop: ".8rem", fontSize: ".9rem" }}>Capture, qualify, score and route every enquiry with LangGraph agents. People take over where judgement is needed.</p>
          </div>
          <div><div className="eyebrow">Product</div>{[["/dashboard", "Dashboard"], ["/pipeline", "Pipeline"], ["/simulator", "Test console"], ["/faq", "FAQ"]].map(([h, t]) => <Link key={h} href={h} className="muted" style={{ display: "block", marginTop: ".5rem" }}>{t}</Link>)}</div>
          <div><div className="eyebrow">Project</div>
            <a href={REPO} className="muted" style={{ display: "block", marginTop: ".5rem" }}>Source on GitHub</a>
            <a href={`${REPO}/blob/main/eval/REPORT.md`} className="muted" style={{ display: "block", marginTop: ".5rem" }}>Evaluation report</a>
            <a href={`${REPO}/blob/main/docs/scoring-rubric.md`} className="muted" style={{ display: "block", marginTop: ".5rem" }}>Scoring rubric</a></div>
          <div><div className="eyebrow">Stack</div>{["LangGraph", "OpenAI", "FastAPI", "Postgres on AWS RDS", "Next.js + GSAP"].map((t) => <div key={t} className="muted" style={{ marginTop: ".5rem" }}>{t}</div>)}</div>
        </div>
        <div className="faint" style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: ".6rem", marginTop: "2.5rem", fontSize: ".8rem" }}>
          <span>© 2026 Leadflow. Built for the Prewise AI Engineer assignment.</span>
          <span><Link href="/privacy">Privacy</Link> · <Link href="/terms">Terms</Link> · Synthetic data only</span>
        </div>
      </div>
    </footer>
  );
}

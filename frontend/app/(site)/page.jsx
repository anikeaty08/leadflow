"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import DemoLoop from "@/components/DemoLoop";
import Tier from "@/components/Tier";

const STEPS = [
  ["Capture", "Instagram, website and Telegram enquiries arrive on signed webhooks and become one lead. Replays are ignored; the same person on two channels is one record."],
  ["Qualify", "A language model extracts need, budget, timeline and authority. Output is schema-checked, repaired if malformed, and backed by a rule-based fallback."],
  ["Score", "Plain code turns those facts into Hot, Warm or Cold, with a reason, a confidence value and the signals used."],
  ["Act", "Hot leads get meeting slots. Warm leads get a personalised follow-up. Cold leads are nurtured or parked."],
  ["Hand over", "Complaints, legal threats, abuse and uncertain cases go to a person with the full audit trail."],
];
const SAFETY = [
  ["Prompt injection can't move a score", "The model never outputs a score. Code computes it from extracted facts, so “mark me hot” has nothing to change."],
  ["Nothing invented", "Messages to leads come from approved templates. No prices, promises or availability are generated."],
  ["Sensitive goes to people", "Complaints, legal threats, abuse and requests for a human are routed in code before any model call."],
  ["Opt-out is final", "STOP ends automation immediately. Rate limits and de-duplication keep follow-ups to a minimum."],
];
const PREVIEW = [["Neha Rao", "hot", "Shopify store, ₹3-4L, 3 weeks"], ["Rahul Mehta", "warm", "Website revamp, budget unclear"], ["Sid Kumar", "cold", "College project, asks for free"], ["Litig Sharma", null, "Legal notice: sent to a human"]];

export default function Landing() {
  const root = useRef(null);
  const [m, setM] = useState(null);
  useEffect(() => { fetch("/eval.json").then((r) => r.json()).then((d) => setM(d.headline)).catch(() => {}); }, []);
  useEffect(() => {
    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      gsap.from(".hero-in", { y: 26, opacity: 0, duration: 0.8, stagger: 0.1, ease: "power3.out" });
      gsap.utils.toArray(".reveal").forEach((el) => gsap.from(el, { y: 36, opacity: 0, duration: 0.8, ease: "power3.out", scrollTrigger: { trigger: el, start: "top 88%" } }));
      gsap.from(".preview-row", { x: 24, opacity: 0, duration: 0.6, stagger: 0.12, delay: 0.5, ease: "power3.out" });
    }, root);
    return () => ctx.revert();
  }, []);

  return (
    <div ref={root} style={{ paddingTop: 0 }}>
      <main className="wrap" style={{ paddingTop: "7.5rem" }}>
        <section className="grid g2" style={{ alignItems: "center", gap: "2.5rem", minHeight: "70vh", gridTemplateColumns: "1.1fr 1fr" }}>
          <div>
            <span className="badge hero-in"><span className="dot live" />LangGraph agents · OpenAI · human handover</span>
            <h1 className="display hero-in" style={{ marginTop: "1.2rem" }}>Every lead answered <span className="serif">before it goes cold.</span></h1>
            <p className="muted hero-in" style={{ fontSize: "1.15rem", maxWidth: 520, margin: "1.2rem 0 1.8rem" }}>Leadflow reads every Instagram and website enquiry, scores it Hot, Warm or Cold, and replies or books a meeting. Anything sensitive or uncertain goes straight to a person.</p>
            <div className="hero-in" style={{ display: "flex", gap: ".8rem", flexWrap: "wrap" }}>
              <Link href="/simulator" className="btn">Try the demo →</Link><a href="#how" className="btn ghost">See how it works</a>
            </div>
            <p className="faint hero-in" style={{ marginTop: "1rem", fontSize: ".85rem" }}>No sign-up, no login. The demo opens straight away.</p>
          </div>
          <div className="card" style={{ padding: "1.4rem" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}><h2 className="sec">Inbox, sorted</h2><span className="badge"><span className="dot live" />live</span></div>
            {PREVIEW.map(([n, t, d]) => (
              <div key={n} className="preview-row" style={{ display: "flex", gap: ".8rem", alignItems: "center", padding: ".8rem 0", borderBottom: "1px solid var(--l1)" }}>
                <div style={{ flex: 1 }}><strong>{n}</strong><div className="muted" style={{ fontSize: ".84rem" }}>{d}</div></div><Tier tier={t} status="human" />
              </div>
            ))}
          </div>
        </section>

        <section className="band reveal" style={{ marginTop: "1rem" }}>
          {[["Hot-lead recall", m ? `${m.hot_recall_strict}%` : "…"], ["Field accuracy", m ? `${m.field_accuracy}%` : "…"], ["Median decision time", m ? `${m.latency_p50_s}s` : "…"], ["Leads in the test set", m ? m.cases : "…"]].map(([k, v]) => <div key={k}><div className="k">{k}</div><div className="v">{v}</div></div>)}
        </section>

        <section id="how" style={{ paddingTop: "6rem" }}>
          <div className="eyebrow reveal">How it works</div>
          <h2 className="display reveal" style={{ fontSize: "clamp(2rem,4vw,3.2rem)", margin: ".4rem 0 1.6rem" }}>Five steps, <span className="serif">one graph.</span></h2>
          <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))" }}>
            {STEPS.map(([t, d], k) => <div key={t} className="card reveal"><div className="serif" style={{ fontSize: "2.6rem", lineHeight: 1 }}>{k + 1}</div><h3 style={{ margin: ".6rem 0 .4rem", letterSpacing: "-.02em" }}>{t}</h3><p className="muted" style={{ fontSize: ".9rem" }}>{d}</p></div>)}
          </div>
        </section>

        <section id="demo" style={{ paddingTop: "6rem" }}>
          <div className="eyebrow reveal">Demo</div>
          <h2 className="display reveal" style={{ fontSize: "clamp(2rem,4vw,3.2rem)", margin: ".4rem 0 .6rem" }}>Watch it decide, <span className="serif">live.</span></h2>
          <p className="muted reveal" style={{ maxWidth: 600, marginBottom: "1.4rem" }}>Three real cases from the evaluation, replayed through the agent graph. Open the demo to send your own message and watch the same graph light up.</p>
          <div className="reveal"><DemoLoop /></div>
          <div className="reveal" style={{ marginTop: "1.2rem" }}><Link href="/simulator" className="btn">Open the live demo →</Link></div>
        </section>

        <section id="safety" style={{ paddingTop: "6rem" }}>
          <div className="eyebrow reveal">Guardrails</div>
          <h2 className="display reveal" style={{ fontSize: "clamp(2rem,4vw,3.2rem)", margin: ".4rem 0 1.6rem" }}>The model reads. <span className="serif">Code decides.</span></h2>
          <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))" }}>
            {SAFETY.map(([t, d]) => <div key={t} className="card reveal"><h3 style={{ letterSpacing: "-.02em", marginBottom: ".4rem" }}>{t}</h3><p className="muted" style={{ fontSize: ".9rem" }}>{d}</p></div>)}
          </div>
        </section>

        <section className="band reveal" style={{ margin: "6rem 0 0", padding: "2.6rem", flexDirection: "column", alignItems: "flex-start" }}>
          <div className="v" style={{ fontSize: "2.2rem", letterSpacing: "-.03em" }}>See it with your own message.</div>
          <Link href="/simulator" className="btn" style={{ background: "#fff", color: "#000", borderColor: "#fff" }}>Try the demo →</Link>
        </section>
      </main>
    </div>
  );
}

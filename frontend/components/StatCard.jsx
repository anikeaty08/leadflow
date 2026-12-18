"use client";
import { useEffect, useRef } from "react";
import gsap from "gsap";

/** Card with a number that counts up whenever the value changes. */
export default function StatCard({ label, value = 0, hint, suffix = "" }) {
  const el = useRef(null), prev = useRef(0);
  useEffect(() => {
    const o = { v: prev.current };
    const t = gsap.to(o, { v: value, duration: 0.9, ease: "power3.out", onUpdate: () => { if (el.current) el.current.textContent = Math.round(o.v) + suffix; } });
    prev.current = value;
    return () => { t.kill(); if (el.current) el.current.textContent = Math.round(value) + suffix; };   // never leave a half-counted number
  }, [value, suffix]);
  return (
    <div className="card" style={{ padding: "1.2rem 1.4rem" }}>
      <div className="eyebrow">{label}</div>
      <div ref={el} style={{ fontSize: "2.6rem", fontWeight: 700, letterSpacing: "-.04em", lineHeight: 1.1, marginTop: ".4rem" }}>0{suffix}</div>
      {hint && <div className="faint" style={{ fontSize: ".8rem", marginTop: ".2rem" }}>{hint}</div>}
    </div>
  );
}

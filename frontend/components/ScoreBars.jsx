"use client";
import { useLayoutEffect, useRef } from "react";
import gsap from "gsap";

export const WEIGHTS = { need: 25, budget: 20, timeline: 20, authority: 15, fit: 10, reachable: 10 };

/** Points awarded per rubric signal, as bars that fill in. */
export default function ScoreBars({ signals = {} }) {
  const root = useRef(null);
  useLayoutEffect(() => {
    gsap.fromTo(root.current.querySelectorAll("i"), { scaleX: 0 }, { scaleX: 1, transformOrigin: "left", duration: 0.9, ease: "expo.out", stagger: 0.06 });
  }, [JSON.stringify(signals)]);
  return (
    <div ref={root} style={{ display: "grid", gap: ".9rem" }}>
      {Object.entries(WEIGHTS).map(([k, max]) => {
        const v = signals[k] ?? 0;
        return (
          <div key={k}>
            <div className="mono" style={{ display: "flex", justifyContent: "space-between", marginBottom: ".35rem" }}><span>{k}</span><span>{v}/{max}</span></div>
            <div className="bar"><i style={{ width: `${(100 * v) / max}%` }} /></div>
          </div>
        );
      })}
    </div>
  );
}

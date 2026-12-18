"use client";
import { useEffect, useRef } from "react";
import gsap from "gsap";

// node id -> [x, y, label]. Reads left to right: intake -> decide -> act.
const NODES = {
  guard: [10, 150, "Guard"], qualify: [150, 150, "Qualify (LLM)"], clarify: [150, 250, "Clarify ⏸"], score: [290, 150, "Score (code)"],
  route: [430, 150, "Route"], book_meeting: [580, 20, "Book meeting"], follow_up: [580, 90, "Follow-up"], nurture: [580, 160, "Nurture"],
  park: [580, 230, "Park"], handover: [580, 300, "Human handover"], opt_out: [10, 250, "Opt-out"],
};
const EDGES = [["guard", "qualify"], ["qualify", "clarify"], ["clarify", "score"], ["qualify", "score"], ["score", "route"], ["route", "book_meeting"],
  ["route", "follow_up"], ["route", "nurture"], ["route", "park"], ["route", "handover"], ["guard", "opt_out"]];
const W = 120, H = 42;
const edge = (a, b) => {
  const [ax, ay] = NODES[a], [bx, by] = NODES[b];
  if (bx > ax) return [ax + W, ay + H / 2, bx, by + H / 2];          // left -> right
  return [ax + W / 2, ay + (by > ay ? H : 0), bx + W / 2, by + (by > ay ? 0 : H)];   // vertical
};

/** The LangGraph, drawn live: visited nodes get an outline, the active one inverts, the rest stay dim. */
export default function FlowGraph({ visited = [], active = null, finalNode = null }) {
  const refs = useRef({});
  useEffect(() => {
    Object.entries(refs.current).forEach(([id, g]) => {
      if (!g) return;
      const on = id === active || id === finalNode, seen = visited.includes(id);
      gsap.to(g.querySelector("rect"), { fill: on ? "#000" : "#fff", duration: 0.35 });
      gsap.to(g.querySelector("text"), { fill: on ? "#fff" : "#000", duration: 0.35 });
      gsap.to(g, { opacity: on || seen ? 1 : 0.28, duration: 0.4 });
      if (id === active) gsap.fromTo(g, { scale: 1.07, transformOrigin: "center" }, { scale: 1, duration: 0.5, ease: "back.out(3)" });
    });
  }, [visited, active, finalNode]);
  return (
    <svg viewBox="0 0 720 350" style={{ width: "100%", height: "auto" }}>
      {EDGES.map(([a, b]) => {
        const [x1, y1, x2, y2] = edge(a, b), lit = visited.includes(a) && visited.includes(b);
        return <line key={a + b} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#000" strokeWidth={lit ? 1.8 : 1} strokeOpacity={lit ? 0.85 : 0.16} strokeDasharray={lit ? "0" : "4 5"} />;
      })}
      {Object.entries(NODES).map(([id, [x, y, label]]) => (
        <g key={id} ref={(el) => (refs.current[id] = el)} opacity={0.28}>
          <rect x={x} y={y} width={W} height={H} rx={12} fill="#fff" stroke="#000" strokeWidth="1.4" />
          <text x={x + W / 2} y={y + H / 2 + 4} textAnchor="middle" fill="#000" fontSize="11.5" fontFamily="ui-monospace, Menlo, Consolas, monospace" letterSpacing=".02em">{label}</text>
        </g>
      ))}
    </svg>
  );
}

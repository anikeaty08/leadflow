"use client";
import { useLayoutEffect, useRef } from "react";
import gsap from "gsap";

/** Re-mounts on every route change: a short rise-and-fade keeps navigation feeling continuous. */
export default function Template({ children }) {
  const el = useRef(null);
  useLayoutEffect(() => {
    const t = gsap.fromTo(el.current, { opacity: 0, y: 14 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out", clearProps: "all" });
    return () => t.kill();
  }, []);
  return <div ref={el}>{children}</div>;
}

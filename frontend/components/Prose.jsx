/** Shared layout for the text pages (FAQ, Privacy, Terms). */
export default function Prose({ eyebrow, title, accent, children }) {
  return (
    <main className="wrap page" style={{ maxWidth: 820 }}>
      <div className="eyebrow">{eyebrow}</div>
      <h1 className="display" style={{ fontSize: "clamp(2.2rem,5vw,3.4rem)", margin: ".4rem 0 2rem" }}>{title} <span className="serif">{accent}</span></h1>
      <div style={{ display: "grid", gap: "1.6rem" }}>{children}</div>
    </main>
  );
}

export function Section({ h, children }) {
  return (<section><h2 className="sec" style={{ marginBottom: ".5rem" }}>{h}</h2><div className="muted" style={{ display: "grid", gap: ".6rem" }}>{children}</div></section>);
}

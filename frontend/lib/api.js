// Empty string = same origin (production, behind the reverse proxy); unset = local dev backend.
export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function get(path) {
  const r = await fetch(`${API}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

export async function post(path, body) {
  const r = await fetch(`${API}${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`${path} ${r.status}`);
  return r.json();
}

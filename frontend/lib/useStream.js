"use client";
import { useEffect, useRef } from "react";
import { API } from "./api";

/** Subscribes to the backend's live agent-event stream (SSE). */
export function useStream(onEvent) {
  const cb = useRef(onEvent);
  cb.current = onEvent;
  useEffect(() => {
    const es = new EventSource(`${API}/api/stream`);
    es.onmessage = (m) => { try { cb.current(JSON.parse(m.data)); } catch {} };
    return () => es.close();
  }, []);
}

"use client";

import { useEffect, useState } from "react";
import { fetchHealth, type Health } from "@/lib/api";

export default function BackendStatus() {
  const [health, setHealth] = useState<Health | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetchHealth(controller.signal)
      .then(setHealth)
      // An abort is this component unmounting, not an unreachable backend — React's
      // dev double-mount would otherwise report a healthy backend as down.
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, []);

  if (failed) {
    return (
      <p className="text-ink-faint">
        Backend unreachable — start it with{" "}
        <code className="normal-case tracking-normal">uvicorn app.api:app --port 8000</code>
      </p>
    );
  }

  if (!health) return <p className="text-ink-faint/60">Waking the index…</p>;

  return (
    <p className="flex items-center gap-2 text-ink-faint">
      <span aria-hidden className="h-[5px] w-[5px] rotate-45 bg-gold" />
      {health.chunks.toLocaleString()} passages indexed
    </p>
  );
}

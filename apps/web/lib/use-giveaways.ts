"use client";

import { useEffect, useState } from "react";
import type { GiveawayFeed } from "@playfeed/contracts";

const MAX_AGE = 24 * 60 * 60 * 1000;

export function useGiveaways(initial: GiveawayFeed | null, initialNow: number) {
  const [feed, setFeed] = useState(initial);
  const [now, setNow] = useState(initialNow);
  const [error, setError] = useState(false);

  useEffect(() => {
    let controller: AbortController | null = null;
    const refresh = async () => {
      if (controller) return;
      controller = new AbortController();
      const active = controller;
      setNow(Date.now());
      try {
        const response = await fetch("/api/giveaways", { cache: "no-store", signal: active.signal });
        if (!response.ok) throw new Error("Offers unavailable");
        const value = await response.json() as GiveawayFeed;
        if (!active.signal.aborted) { setFeed(value); setError(false); setNow(Date.now()); }
      } catch {
        if (!active.signal.aborted) setError(true);
      } finally {
        if (controller === active) controller = null;
      }
    };
    if (!initial?.last_success_at) void refresh();
    const timer = window.setInterval(refresh, 60_000);
    const visible = () => { if (document.visibilityState === "visible") void refresh(); };
    document.addEventListener("visibilitychange", visible);
    return () => { controller?.abort(); window.clearInterval(timer); document.removeEventListener("visibilitychange", visible); };
  }, [initial]);

  const stale = Boolean(feed?.stale || (feed?.last_success_at && now - Date.parse(feed.last_success_at) > MAX_AGE));
  const available = stale ? [] : (feed?.items || []).filter((item) => !item.ends_at || Date.parse(item.ends_at) > now);
  const unavailable = Boolean(error || feed?.last_error || stale);
  const pending = !feed?.last_success_at && !unavailable;
  return { feed, available, unavailable, pending };
}

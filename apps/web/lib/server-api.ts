import "server-only";
import type { Feed, GiveawayFeed } from "@playfeed/contracts";

export function apiEndpoint(path: string) {
  return new URL(path, process.env.API_URL || "http://127.0.0.1:8000");
}

export async function initialFeed(): Promise<Feed | null> {
  try {
    const response = await fetch(apiEndpoint("/v1/feed?limit=24&credited_thumbnails=true"), {
      cache: "no-store", signal: AbortSignal.timeout(6000),
    });
    if (!response.ok) return null;
    return await response.json() as Feed;
  } catch {
    return null;
  }
}


export async function initialGiveaways(): Promise<GiveawayFeed | null> {
  try {
    const response = await fetch(apiEndpoint("/v1/giveaways"), {
      cache: "no-store", signal: AbortSignal.timeout(6000),
    });
    return response.ok ? await response.json() as GiveawayFeed : null;
  } catch {
    return null;
  }
}

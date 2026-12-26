import "server-only";
import type { Feed } from "@playfeed/contracts";

export function apiEndpoint(path: string) {
  return new URL(path, process.env.API_URL || "http://127.0.0.1:8000");
}

export async function initialFeed(): Promise<Feed | null> {
  try {
    const response = await fetch(apiEndpoint("/v1/feed?limit=24"), {
      cache: "no-store", signal: AbortSignal.timeout(6000),
    });
    if (!response.ok) return null;
    return await response.json() as Feed;
  } catch {
    return null;
  }
}

import { apiEndpoint } from "@/lib/server-api";

export const dynamic = "force-dynamic";
export async function GET(request: Request) {
  try {
    const upstream = await fetch(apiEndpoint("/v1/events"), { cache: "no-store", signal: request.signal });
    if (!upstream.ok || !upstream.body) return new Response("Unavailable", { status: 503 });
    return new Response(upstream.body, {
      headers: { "Content-Type": "text/event-stream", "Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no" },
    });
  } catch {
    return new Response("Unavailable", { status: 503 });
  }
}

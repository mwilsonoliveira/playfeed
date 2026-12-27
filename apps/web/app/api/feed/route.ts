import { apiEndpoint } from "@/lib/server-api";

export const dynamic = "force-dynamic";
export async function GET(request: Request) {
  try {
    const url = apiEndpoint("/v1/feed");
    url.search = new URL(request.url).search;
    url.searchParams.set("credited_thumbnails", "true");
    const upstream = await fetch(url, { cache: "no-store", signal: AbortSignal.timeout(8000) });
    return new Response(upstream.body, {
      status: upstream.status, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  } catch {
    return Response.json({ detail: "Feed temporariamente indisponível" }, { status: 503 });
  }
}

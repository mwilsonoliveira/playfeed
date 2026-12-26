import { apiEndpoint } from "@/lib/server-api";

export const dynamic = "force-dynamic";
export async function GET() {
  try {
    const upstream = await fetch(apiEndpoint("/v1/giveaways"), { cache: "no-store", signal: AbortSignal.timeout(6000) });
    if (!upstream.ok) throw new Error("Offers unavailable");
    return new Response(upstream.body, { headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
  } catch {
    return Response.json({ detail: "Ofertas temporariamente indisponíveis" }, { status: 503 });
  }
}

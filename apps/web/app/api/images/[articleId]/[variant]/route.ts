import { apiEndpoint } from "@/lib/server-api";

export const dynamic = "force-dynamic";
const VARIANTS = new Set(["low", "card", "hero"]);

export async function GET(_request: Request, { params }: { params: Promise<{ articleId: string; variant: string }> }) {
  const { articleId, variant } = await params;
  if (!/^[a-f0-9]{64}$/.test(articleId) || !VARIANTS.has(variant)) return new Response(null, { status: 404 });
  try {
    // Only an internal API article ID + registered size, never a remote URL.
    const response = await fetch(apiEndpoint(`/v1/images/${articleId}/${variant}`), {
      cache: "no-store", signal: AbortSignal.timeout(18_000),
    });
    if (!response.ok || response.headers.get("content-type") !== "image/webp") {
      return new Response(null, { status: 404, headers: { "Cache-Control": "public, max-age=60" } });
    }
    return new Response(response.body, {
      headers: {
        "Content-Type": "image/webp",
        "Cache-Control": response.headers.get("cache-control") || "public, max-age=86400",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch {
    return new Response(null, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}

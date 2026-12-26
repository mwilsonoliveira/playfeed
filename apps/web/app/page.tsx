import { initialFeed } from "@/lib/server-api";
import { NewsPortal } from "@/components/news-portal";

export const dynamic = "force-dynamic";
export default async function Page() {
  // Server-only request timestamp; deliberately serialized once for stable hydration.
  // eslint-disable-next-line react-hooks/purity
  return <NewsPortal initial={await initialFeed()} initialNow={Date.now()} />;
}

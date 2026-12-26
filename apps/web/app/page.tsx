import { initialFeed, initialGiveaways } from "@/lib/server-api";
import { NewsPortal } from "@/components/news-portal";

export const dynamic = "force-dynamic";
export default async function Page() {
  const [feed, giveaways] = await Promise.all([initialFeed(), initialGiveaways()]);
  // Server-only request timestamp; deliberately serialized once for stable hydration.
  // eslint-disable-next-line react-hooks/purity
  return <NewsPortal initial={feed} initialGiveaways={giveaways} initialNow={Date.now()} />;
}

import { GamesSkeleton } from "@/components/games-portal";
import { AdSlot } from "@/components/giveaway-ui";
import { SiteHeader } from "@/components/site-shell";
import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return <><SiteHeader active="games"/><main className="site-main games-main"><div className="update-row"><Skeleton className="ml-auto w-44 h-3"/></div>
    <div className="games-layout"><div className="games-content"><div className="section-toolbar games-toolbar"><h1>Jogos grátis</h1><Skeleton className="w-40 h-8"/></div><GamesSkeleton/></div><aside className="feed-sidebar games-sidebar"><AdSlot/></aside></div>
  </main></>;
}

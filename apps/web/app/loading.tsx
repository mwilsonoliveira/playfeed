import { Brand } from "@/components/brand";
import { FeedSkeleton } from "@/components/feed-skeleton";
import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return <><header className="site-header"><div className="header-inner"><Brand/></div></header>
    <main className="site-main"><div className="update-row"><Skeleton className="ml-auto w-44 h-3"/></div>
      <div className="highlights highlights-loading"><Skeleton className="h-96 w-full"/><div className="highlight-sidebar">{Array.from({ length: 3 }, (_, i) => <Skeleton key={i} className="h-28 w-full"/>)}</div></div>
      <div className="feed-layout"><div className="feed-primary"><div className="section-toolbar"><Skeleton className="w-48 h-7"/><Skeleton className="w-32 h-8"/></div><FeedSkeleton/></div>
        <div className="feed-sidebar"><Skeleton className="w-full h-64"/><Skeleton className="w-full h-40"/></div></div></main></>;
}

import { Brand } from "@/components/brand";
import { FeedSkeleton } from "@/components/feed-skeleton";
import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return <><header className="site-header"><div className="header-inner"><Brand/></div></header>
    <main className="site-main"><section className="intro"><div><Skeleton className="w-52 h-4"/><Skeleton className="mt-5 w-80 max-w-full h-16"/><Skeleton className="mt-4 w-96 max-w-full h-5"/></div></section>
      <div className="mb-6"><Skeleton className="w-56 h-8"/></div><FeedSkeleton/></main></>;
}

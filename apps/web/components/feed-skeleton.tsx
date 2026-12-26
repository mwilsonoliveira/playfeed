import { Skeleton } from "@/components/ui/skeleton";

export function FeedSkeleton() {
  return <div role="status" aria-label="Carregando notícias" className="editorial-list">
    {Array.from({ length: 4 }, (_, i) => <div className="editorial-row" key={i}>
      <div className="editorial-copy"><Skeleton className="h-3 w-32 max-w-full"/><Skeleton className="h-6 w-full"/><Skeleton className="h-5 w-3/4"/><Skeleton className="h-3 w-1/2"/></div>
      <Skeleton className="aspect-[16/10] w-full rounded-lg"/>
    </div>)}
    <span className="sr-only">Carregando as últimas notícias.</span>
  </div>;
}

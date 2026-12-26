import { Skeleton } from "@/components/ui/skeleton";

export function FeedSkeleton() {
  return <div role="status" aria-label="Carregando notícias" className="mosaic skeleton-grid">
    {Array.from({ length: 6 }, (_, i) => <div className={`skeleton-card ${i === 0 ? "skeleton-featured" : ""}`} key={i}>
      <Skeleton className="h-4 w-28" />
      <div className="grow" />
      <Skeleton className="h-6 w-11/12" /><Skeleton className="h-6 w-3/4" />
      <Skeleton className="h-3 w-32 mt-4" />
    </div>)}
    <span className="sr-only">Carregando as últimas notícias.</span>
  </div>;
}

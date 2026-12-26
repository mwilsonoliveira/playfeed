import { ArrowUpRight, Clock } from "lucide-react";
import type { Article } from "@playfeed/contracts";
import { formatDate } from "@/lib/feed";
import { cn } from "@/lib/utils";

const theme: Record<string, string> = {
  "playstation-br": "ps",
  "xbox-br": "xbox",
  gematsu: "gematsu",
  rps: "rps",
};

export function ArticleCard({ article, featured = false, compact = false }: {
  article: Article; featured?: boolean; compact?: boolean;
}) {
  return <a className={cn("news-card", featured && "featured-card", compact && "compact-card")}
    data-theme={theme[article.source_id] || "default"} data-testid="article-card"
    href={article.url} target="_blank" rel="noopener noreferrer">
    <div className={cn("card-art", article.image_url && "has-image")} aria-hidden="true">
      {article.image_url && (
        // RSS URLs are explicit source opt-ins, and aren't fetched by the Next server.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={article.image_url} alt="" loading={featured ? "eager" : "lazy"} referrerPolicy="no-referrer" />
      )}
      {!article.image_url && <><div className="art-rings" /><span className="art-letter">{article.source_name[0]}</span></>}
    </div>
    <div className="card-shade" />
    <div className="card-content">
      <div className="card-top">
        <span className="publisher"><span className="publisher-dot" />{article.source_name}</span>
        {article.language !== "pt-BR" && <span className="language-tag">EN</span>}
      </div>
      <div className="card-bottom">
        {featured && <span className="feature-label">MAIS RECENTE</span>}
        <h3>{article.title}</h3>
        <div className="card-meta"><span><Clock size={14}/>{formatDate(article.published_at)}</span><span className="card-arrow" aria-label="Abrir notícia em nova aba"><ArrowUpRight size={19}/></span></div>
      </div>
    </div>
  </a>;
}

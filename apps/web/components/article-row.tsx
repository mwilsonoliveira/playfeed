import { ArrowUpRight } from "lucide-react";
import type { Article } from "@playfeed/contracts";
import { formatDate } from "@/lib/feed";
import { ArticleArt, ThumbnailCredit, theme } from "./article-card";

export function ArticleRow({ article }: { article: Article }) {
  return <a className="editorial-row" data-testid="article-card" href={article.url} target="_blank" rel="noopener noreferrer">
    <div className="editorial-image news-card" data-theme={theme[article.source_id] || "default"}><ArticleArt article={article}/></div>
    <div className="editorial-copy">
      <div className="editorial-meta"><span>{article.source_name}</span><span>·</span><time dateTime={article.published_at}>{formatDate(article.published_at)}</time>{article.language !== "pt-BR" && <span className="language-tag">EN</span>}</div>
      <h3>{article.title}</h3>
      {article.excerpt && <p>{article.excerpt}</p>}
      <ThumbnailCredit article={article}/>
      <span className="editorial-link">Ler notícia <ArrowUpRight size={14} aria-hidden="true"/></span>
    </div>
  </a>;
}

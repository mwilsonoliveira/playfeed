import { ArrowUpRight, Clock } from "lucide-react";
import type { Article } from "@playfeed/contracts";
import { formatDate } from "@/lib/feed";
import { ProgressiveImage } from "./progressive-image";

export const theme: Record<string, string> = {
  "ign-br": "ign", adrenaline: "adrenaline", "flow-games": "flow", "g1-games": "g1",
  "canaltech-games": "canaltech", gamevicio: "gamevicio", gameblast: "gameblast", "nd-games": "nd",
  "playstation-br": "ps",
  "xbox-br": "xbox",
  gematsu: "gematsu",
  rps: "rps",
};

export function ArticleArt({ article, variant = "card", eager = false }: {
  article: Article; variant?: "card" | "hero"; eager?: boolean;
}) {
  return <div className="card-art" aria-hidden="true">
    <div className="art-rings" /><span className="art-letter">{article.source_name[0]}</span>
    <ProgressiveImage key={article.id + article.image_url} article={article} variant={variant} eager={eager}/>
  </div>;
}

export function ThumbnailCredit({ article }: { article: Article }) {
  if (!article.image_url) return null;
  // Local fixtures and unlicensed publisher-feed images identify their source without implying a license.
  if (article.thumbnail_license && article.author) {
    return <span className="thumbnail-credit">Matéria: {article.author} · {article.source_name} · CC BY-SA{article.image_credit ? ` · Imagem: ${article.image_credit}` : ""}</span>;
  }
  return <span className="thumbnail-credit">Miniatura da fonte: {article.source_name}{article.image_credit ? ` · Imagem: ${article.image_credit}` : ""}{article.author ? ` · Matéria: ${article.author}` : ""}</span>;
}

export function ArticleCard({ article }: { article: Article }) {
  return <a className="news-card" data-theme={theme[article.source_id] || "default"} data-testid="article-card"
    href={article.url} target="_blank" rel="noopener noreferrer">
    <ArticleArt article={article}/>
    <div className="card-shade" />
    <div className="card-content">
      <div className="card-top">
        <span className="publisher"><span className="publisher-dot" />{article.source_name}</span>
        {article.language !== "pt-BR" && <span className="language-tag">EN</span>}
      </div>
      <div className="card-bottom">
        <h3>{article.title}</h3>
        <ThumbnailCredit article={article}/>
        <div className="card-meta"><span><Clock size={14}/>{formatDate(article.published_at)}</span><span className="card-arrow" aria-label="Abrir notícia em nova aba"><ArrowUpRight size={19}/></span></div>
      </div>
    </div>
  </a>;
}

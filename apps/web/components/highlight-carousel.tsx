"use client";

import { ArrowUpRight, ChevronLeft, ChevronRight, Pause, Play } from "lucide-react";
import { useEffect, useState } from "react";
import type { Article } from "@playfeed/contracts";
import { formatDate } from "@/lib/feed";
import { ArticleArt, theme } from "./article-card";

const ROTATION_MS = 7000;
export function HighlightCarousel({ articles }: { articles: Article[] }) {
  const items = articles.slice(0, 6);
  const [selected, setSelected] = useState<string | null>(null);
  const [paused, setPaused] = useState(false);
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const index = Math.max(0, items.findIndex((article) => article.id === selected));
  const article = items[index];
  const ids = items.map((item) => item.id).join(",");
  const count = items.length;

  useEffect(() => {
    if (count < 2 || paused || hovered || focused) return;
    const timer = window.setInterval(() => {
      if (document.hidden || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
      const list = ids.split(",");
      setSelected((current) => list[(Math.max(0, list.indexOf(current || "")) + 1) % list.length]);
    }, ROTATION_MS);
    return () => window.clearInterval(timer);
  }, [ids, count, paused, hovered, focused, index]);

  if (!article) return null;
  const move = (direction: number) => setSelected(items[(index + direction + count) % count].id);
  const previews = Array.from({ length: Math.min(3, count - 1) }, (_, offset) => items[(index + offset + 1) % count]);

  return <section className="highlights" aria-label="Notícias em destaque" aria-roledescription="carrossel"
    onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
    onFocusCapture={() => setFocused(true)}
    onBlurCapture={(event) => { if (!event.currentTarget.contains(event.relatedTarget)) setFocused(false); }}>
    <div className="highlight-main">
      <a className="highlight-slide news-card" data-theme={theme[article.source_id] || "default"}
        data-testid="highlight-current" key={article.id} href={article.url} target="_blank" rel="noopener noreferrer">
        <ArticleArt article={article} variant="hero" eager/>
        <div className="card-shade"/>
        <div className="highlight-content">
          <div className="highlight-kicker"><span className="highlight-tag">EM DESTAQUE</span><span>{article.source_name}</span></div>
          <h2>{article.title}</h2>
          <div className="highlight-meta"><span>{formatDate(article.published_at)}</span><ArrowUpRight size={22} aria-hidden="true"/></div>
        </div>
      </a>
      {count > 1 && <div className="highlight-controls">
        <div className="highlight-dots" aria-label="Selecionar destaque">
          {items.map((item, position) => <button key={item.id} type="button" aria-label={`Destaque ${position + 1}: ${item.title}`}
            aria-pressed={position === index} onClick={() => setSelected(item.id)} className={position === index ? "active" : ""}/>)}
        </div>
        <div className="highlight-buttons">
          <button type="button" aria-label={paused ? "Reproduzir destaques" : "Pausar destaques"} aria-pressed={paused} onClick={() => setPaused((value) => !value)}>{paused ? <Play size={16}/> : <Pause size={16}/>}</button>
          <button type="button" aria-label="Destaque anterior" onClick={() => move(-1)}><ChevronLeft size={20}/></button>
          <button type="button" aria-label="Próximo destaque" onClick={() => move(1)}><ChevronRight size={20}/></button>
        </div>
      </div>}
    </div>
    {previews.length > 0 && <div className="highlight-sidebar">
      <div className="highlight-sidebar-heading"><span>Também em destaque</span><span>{index + 1} / {count}</span></div>
      {previews.map((item) => <button type="button" className="highlight-preview" key={item.id}
        aria-label={`Selecionar notícia: ${item.title}`} onClick={() => setSelected(item.id)}>
        <span className="highlight-preview-art news-card" data-theme={theme[item.source_id] || "default"}><ArticleArt article={item}/></span>
        <span className="highlight-preview-copy"><span className="highlight-preview-source">{item.source_name}</span><strong>{item.title}</strong></span>
        <ChevronRight className="highlight-preview-chevron" size={17} aria-hidden="true"/>
      </button>)}
    </div>}
  </section>;
}

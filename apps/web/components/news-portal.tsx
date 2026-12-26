"use client";

import { ArrowDown, ArrowUpRight, CircleAlert, Globe, Radio, Search, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Feed, GiveawayFeed, RevisionEvent } from "@playfeed/contracts";
import { formatDate, freshness, mergePages, queryString } from "@/lib/feed";
import { Button } from "@/components/ui/button";
import { Brand } from "./brand";
import { ArticleCard } from "./article-card";
import { FeedSkeleton } from "./feed-skeleton";
import { HighlightCarousel } from "./highlight-carousel";
import { BackToTop } from "./back-to-top";
import { ArticleRow } from "./article-row";
import { Select } from "./ui/select";
import { AdSlot, FreeGames } from "./free-games";

type Strategy = "replace" | "refresh" | "append";
const EMPTY_FEED: Feed = { items: [], total: 0, offset: 0, limit: 24, revision: -1, last_checked_at: null, last_success_at: null, sources: [] };

export function NewsPortal({ initial, initialGiveaways, initialNow }: { initial: Feed | null; initialGiveaways: GiveawayFeed | null; initialNow: number }) {
  const [feed, setFeed] = useState(initial || EMPTY_FEED);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(!initial);
  const [now, setNow] = useState(initialNow);
  const activeRequest = useRef<AbortController | null>(null);
  const latestRevision = useRef(feed.revision);
  const firstRender = useRef(true);

  useEffect(() => { latestRevision.current = feed.revision; }, [feed.revision]);
  useEffect(() => {
    const timer = window.setTimeout(() => setSearch(query.trim()), 350);
    return () => window.clearTimeout(timer);
  }, [query]);

  const load = useCallback(async (strategy: Strategy, offset = 0) => {
    if (strategy === "refresh" && activeRequest.current) return;
    activeRequest.current?.abort();
    const controller = new AbortController();
    activeRequest.current = controller;
    if (strategy !== "refresh") setBusy(true);
    try {
      let response = await fetch(`/api/feed?${queryString(search, source, offset)}`, { cache: "no-store", signal: controller.signal });
      if (!response.ok) throw new Error("Feed unavailable");
      let next = await response.json() as Feed;
      if (strategy === "append" && latestRevision.current !== next.revision) {
        response = await fetch(`/api/feed?${queryString(search, source)}`, { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw new Error("Feed unavailable");
        next = await response.json() as Feed;
        strategy = "replace";
      }
      if (controller.signal.aborted) return;
      setFeed((previous) => {
        if (strategy === "append") return mergePages(previous, next);
        if (strategy === "refresh" && previous.revision === next.revision) return { ...next, items: previous.items };
        return next;
      });
      setError(false);
      setNow(Date.now());
    } catch {
      if (!controller.signal.aborted) setError(true);
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        setBusy(false);
      }
    }
  }, [search, source]);

  useEffect(() => {
    if (firstRender.current) {
      firstRender.current = false;
      if (initial) return;
    }
    // Initial fetch or a changed filter. Load from the beginning.
    void load("replace");
    return () => activeRequest.current?.abort();
  }, [load, initial]);

  useEffect(() => {
    // A persistent revision event notifies open pages, while the timer also refreshes source status.
    const stream = new EventSource("/api/events");
    stream.addEventListener("revision", (event) => {
      try {
        const value = JSON.parse(event.data) as RevisionEvent;
        if (value.revision !== latestRevision.current) void load("refresh");
      } catch { /* Ignore malformed stream events; periodic refresh will recover. */ }
    });
    const timer = window.setInterval(() => { setNow(Date.now()); void load("refresh"); }, 60_000);
    const visible = () => {
      if (document.visibilityState === "visible") void load("refresh");
    };
    document.addEventListener("visibilitychange", visible);
    return () => {
      stream.close();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [load]);

  const state = freshness(feed, now);
  const enabled = feed.sources.filter((item) => item.enabled);
  const filtered = Boolean(search || source);
  const activeSource = enabled.find((item) => item.id === source);
  const clear = () => { setSource(""); setQuery(""); setSearch(""); };

  return <>
    <header className="site-header">
      <div className="header-inner">
        <Brand />
        <nav className="desktop-nav" aria-label="Navegação principal">
          <a className="nav-active" href="#noticias">Últimas notícias</a>
          <a href="#jogos-gratis">Jogos grátis</a>
          <a href="#fontes">Fontes</a>
        </nav>
        <label className="search-field">
          <Search size={18} aria-hidden="true"/>
          <input aria-label="Buscar notícias" placeholder="Buscar notícias..." value={query}
            maxLength={150} onChange={(event) => setQuery(event.target.value)} />
          {query && <button type="button" aria-label="Limpar busca" onClick={() => { setQuery(""); setSearch(""); }}><X size={15}/></button>}
        </label>
      </div>
    </header>
    <main className="site-main" id="noticias">
      <div className="update-row" aria-label="Horário da última atualização">
        <span>Última atualização {feed.last_success_at ? <time dateTime={feed.last_success_at}>{formatDate(feed.last_success_at, true)}</time> : "— aguardando coleta"}</span>
      </div>
      <h1 className="sr-only">Playfeed — Notícias de games</h1>
      {!filtered && feed.items.length > 0 && <HighlightCarousel articles={feed.items}/>}
      <div className="feed-layout">
        <div className="feed-primary">
          <div className="section-toolbar">
            <div className="section-title"><h2>{filtered ? "Resultados" : "Últimas notícias"}</h2><span className="results-count">{feed.total} {feed.total === 1 ? "notícia" : "notícias"}</span></div>
            <Select label="Filtrar por fonte" value={source || "all"} onValueChange={(value) => setSource(value === "all" ? "" : value)}
              options={[{value:"all", label:"Todas as fontes"}, ...enabled.map((item) => ({value:item.id, label:item.name}))]} className="source-select"/>
          </div>
      {filtered && <div className="applied-filters"><span>{activeSource ? activeSource.name : "Todas as fontes"}{search ? ` · “${search}”` : ""}</span><Button variant="ghost" onClick={clear}><X size={14}/> Limpar filtros</Button></div>}
      {(error || state === "stale" || state === "partial") && <div className="notice" role="status"><CircleAlert size={18}/><span>{error ? "Não foi possível atualizar as notícias. As últimas notícias disponíveis foram preservadas." : state === "stale" ? "A última coleta bem-sucedida ocorreu há mais de 30 minutos." : "Algumas fontes não responderam à última coleta. As notícias anteriores foram preservadas."}</span>{error && <Button variant="outline" onClick={() => void load("replace")}>Tentar novamente</Button>}</div>}
      {busy && feed.items.length === 0 ? <FeedSkeleton /> : feed.items.length ? <section aria-label="Lista de notícias" className="editorial-list" aria-busy={busy}>
          {feed.items.slice(0, 4).map((article) => <ArticleRow key={article.id} article={article}/>)}
        </section> : <section className="empty-state" aria-live="polite">
        <div className="empty-symbol">{filtered ? <Search size={34}/> : <Radio size={34}/>}</div>
        <h3>{filtered ? "Nenhuma notícia encontrada" : "O feed está sendo preparado"}</h3>
        <p>{filtered ? "Tente outro termo ou selecione todas as fontes." : "As notícias aparecerão aqui após a primeira coleta bem-sucedida."}</p>
        <Button variant="outline" onClick={filtered ? clear : () => void load("replace")}>{filtered ? "Limpar filtros" : "Verificar novamente"}</Button>
      </section>}
        </div>
        <aside className="feed-sidebar" aria-label="Jogos grátis e publicidade">
          <FreeGames initial={initialGiveaways} initialNow={initialNow}/>
          <AdSlot/>
        </aside>
        <div className="feed-mosaic">
          {feed.items.length > 4 && <section aria-label="Mosaico de notícias" className="mosaic" aria-busy={busy}>
            {feed.items.slice(4).map((article) => <ArticleCard key={article.id} article={article}/>)}
          </section>}
          {feed.items.length > 0 && feed.items.length < feed.total && <div className="load-more"><Button variant="outline" disabled={busy} onClick={() => void load("append", feed.items.length)}>{busy ? "Carregando..." : "Carregar mais"}<ArrowDown size={16}/></Button></div>}
        </div>
      </div>
      <section className="sources-section" id="fontes">
        <div className="section-title"><h2><Globe size={21}/> Fontes do Playfeed</h2></div>
        <div className="source-list">
          {enabled.map((item) => <a className="source-link" key={item.id} href={item.homepage} target="_blank" rel="noopener noreferrer">{item.name} <ArrowUpRight size={13}/></a>)}
          {!enabled.length && <p className="text-zinc-400 text-sm">Fontes indisponíveis no momento.</p>}
        </div>
      </section>
    </main>
    <footer className="site-footer">
      <div className="footer-inner"><Brand footer/><p>As notícias pertencem aos respectivos portais. O Playfeed direciona você às publicações originais.</p><a href="#noticias">Voltar ao topo ↑</a></div>
    </footer>
    <BackToTop/>
  </>;
}

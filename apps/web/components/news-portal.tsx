"use client";

import { ArrowDown, ArrowUpRight, CircleAlert, Globe, Radio, Search, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Feed, GiveawayFeed, RevisionEvent } from "@playfeed/contracts";
import { formatDate, freshness, mergePages, queryString } from "@/lib/feed";
import { Button } from "@/components/ui/button";
import { SiteHeader, SiteFooter, SearchField } from "./site-shell";
import { ArticleCard } from "./article-card";
import { FeedSkeleton } from "./feed-skeleton";
import { HighlightCarousel } from "./highlight-carousel";
import { BackToTop } from "./back-to-top";
import { ArticleRow } from "./article-row";
import { Select } from "./ui/select";
import { FreeGames } from "./free-games";
import { AdSlot } from "./giveaway-ui";

type Strategy = "replace" | "refresh" | "append";
const EMPTY_FEED: Feed = { items: [], total: 0, offset: 0, limit: 24, revision: -1, last_checked_at: null, last_success_at: null, sources: [] };

export function NewsPortal({ initial, initialGiveaways, initialNow }: { initial: Feed | null; initialGiveaways: GiveawayFeed | null; initialNow: number }) {
  const [feed, setFeed] = useState(initial || EMPTY_FEED);
  // SSR uses the unfiltered feed. Subsequent highlight reads never depend on the list filters.
  const [globalFeed, setGlobalFeed] = useState(initial);
  const [highlightError, setHighlightError] = useState(!initial);
  const highlightRequest = useRef<AbortController | null>(null);
  const highlightRevision = useRef(initial?.revision ?? -1);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(!initial);
  const [now, setNow] = useState(initialNow);
  const activeRequest = useRef<AbortController | null>(null);
  const latestRevision = useRef(feed.revision);
  const firstRender = useRef(true);
  const sidebarRef = useRef<HTMLElement>(null);
  const [sidebarFits, setSidebarFits] = useState(false);

  useEffect(() => {
    const sidebar = sidebarRef.current;
    if (!sidebar) return;
    // Allow the sticky column only when its entire contents fit below the header,
    // including a small bottom margin. Offer refreshes and wrapped titles can change its height.
    const measure = () => setSidebarFits(sidebar.getBoundingClientRect().height + 90 + 16 <= window.innerHeight);
    const observer = new ResizeObserver(measure);
    observer.observe(sidebar);
    window.addEventListener("resize", measure);
    return () => { observer.disconnect(); window.removeEventListener("resize", measure); };
  }, []);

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

  const refreshHighlights = useCallback(async () => {
    if (highlightRequest.current) return;
    const controller = new AbortController();
    highlightRequest.current = controller;
    try {
      const response = await fetch("/api/feed?limit=6&offset=0", { cache: "no-store", signal: controller.signal });
      if (!response.ok) throw new Error("Highlights unavailable");
      const next = await response.json() as Feed;
      if (!controller.signal.aborted) {
        highlightRevision.current = next.revision;
        setGlobalFeed(next);
        setHighlightError(false);
        setNow(Date.now());
      }
    } catch {
      if (!controller.signal.aborted) setHighlightError(true);
    } finally {
      if (highlightRequest.current === controller) highlightRequest.current = null;
    }
  }, []);

  useEffect(() => {
    const timer = !initial ? window.setTimeout(() => void refreshHighlights(), 0) : undefined;
    return () => {
      window.clearTimeout(timer);
      highlightRequest.current?.abort();
      highlightRequest.current = null;
    };
  }, [initial, refreshHighlights]);

  useEffect(() => {
    // One persistent revision stream, two independent reads. Filter changes never alter the
    // global highlight query; the timer also refreshes source status.
    const stream = new EventSource("/api/events");
    stream.addEventListener("revision", (event) => {
      try {
        const value = JSON.parse(event.data) as RevisionEvent;
        if (value.revision !== latestRevision.current) void load("refresh");
        if (value.revision !== highlightRevision.current) void refreshHighlights();
      } catch { /* Ignore malformed stream events; periodic refresh will recover. */ }
    });
    const refresh = () => { setNow(Date.now()); void load("refresh"); void refreshHighlights(); };
    const timer = window.setInterval(refresh, 60_000);
    const visible = () => {
      if (document.visibilityState === "visible") refresh();
    };
    document.addEventListener("visibilitychange", visible);
    return () => {
      stream.close();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [load, refreshHighlights]);

  const state = freshness(globalFeed || feed, now);
  const enabled = (globalFeed || feed).sources.filter((item) => item.enabled);
  const updatedAt = (globalFeed || feed).last_success_at;
  const filtered = Boolean(search || source);
  const clear = () => { setSource(""); setQuery(""); setSearch(""); };

  return <>
    <SiteHeader active="news"><SearchField label="Buscar notícias" value={query} onChange={(value) => { setQuery(value); if (!value) setSearch(""); }}/></SiteHeader>
    <main className="site-main" id="noticias">
      <div className="update-row" aria-label="Horário da última atualização">
        <span>Última atualização {updatedAt ? <time dateTime={updatedAt}>{formatDate(updatedAt, true)}</time> : "— aguardando coleta"}</span>
      </div>
      <h1 className="sr-only">Playfeed — Notícias de games</h1>
      {globalFeed && globalFeed.items.length > 0 && <HighlightCarousel articles={globalFeed.items}/>}
      <div className="feed-layout">
        <div className="feed-primary">
          <div className="section-toolbar">
            <div className="section-title">
              <h2>{filtered ? "Resultados" : "Últimas notícias"}</h2>
              {filtered && <Button variant="ghost" className="clear-filters" onClick={clear}><X size={14}/> Limpar filtros</Button>}
              <span className="results-count">{feed.total} {feed.total === 1 ? "notícia" : "notícias"}</span>
            </div>
            <Select label="Filtrar por fonte" value={source || "all"} onValueChange={(value) => setSource(value === "all" ? "" : value)}
              options={[{value:"all", label:"Todas as fontes"}, ...enabled.map((item) => ({value:item.id, label:item.name}))]} className="source-select"/>
          </div>
          {(error || highlightError || state === "stale" || state === "partial") && <div className="notice" role="status"><CircleAlert size={18}/><span>{error ? "Não foi possível atualizar as notícias. As últimas notícias disponíveis foram preservadas." : highlightError ? "Não foi possível atualizar os destaques. As últimas notícias disponíveis foram preservadas." : state === "stale" ? "A última coleta bem-sucedida ocorreu há mais de 30 minutos." : "Algumas fontes não responderam à última coleta. As notícias anteriores foram preservadas."}</span>{(error || highlightError) && <Button variant="outline" onClick={() => { void load("replace"); void refreshHighlights(); }}>Tentar novamente</Button>}</div>}
          {busy && feed.items.length === 0 ? <FeedSkeleton /> : feed.items.length ? <section aria-label="Lista de notícias" className="editorial-list" aria-busy={busy}>
            {feed.items.slice(0, 4).map((article) => <ArticleRow key={article.id} article={article}/>)}
          </section> : <section className="empty-state" aria-live="polite">
            <div className="empty-symbol">{filtered ? <Search size={34}/> : <Radio size={34}/>}</div>
            <h3>{filtered ? "Nenhuma notícia encontrada" : "O feed está sendo preparado"}</h3>
            <p>{filtered ? "Tente outro termo ou selecione todas as fontes." : "As notícias aparecerão aqui após a primeira coleta bem-sucedida."}</p>
            {!filtered && <Button variant="outline" onClick={() => { void load("replace"); void refreshHighlights(); }}>Verificar novamente</Button>}
          </section>}
        </div>
        <aside ref={sidebarRef} className="feed-sidebar home-sidebar" data-sticky={sidebarFits} aria-label="Jogos grátis e publicidade">
          <AdSlot/>
          <FreeGames initial={initialGiveaways} initialNow={initialNow}/>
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
    <SiteFooter topHref="#noticias">As notícias pertencem aos respectivos portais. O Playfeed direciona você às publicações originais. {" "}
      Miniaturas GameBlast: conteúdo próprio sob <a href="https://creativecommons.org/licenses/by-sa/3.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 3.0</a>, redimensionado pelo Playfeed; consulte os <a href="https://www.gameblast.com.br/p/termos-de-uso.html" target="_blank" rel="noopener noreferrer">termos da fonte</a> e os direitos de terceiros.</SiteFooter>
    <BackToTop/>
  </>;
}

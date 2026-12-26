"use client";

import { Activity, ArrowDown, ArrowUpRight, CircleAlert, Filter, Globe, Radio, RefreshCw, Search, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Feed, RevisionEvent } from "@playfeed/contracts";
import { formatDate, freshness, mergePages, queryString } from "@/lib/feed";
import { Button } from "@/components/ui/button";
import { Brand } from "./brand";
import { ArticleCard } from "./article-card";
import { FeedSkeleton } from "./feed-skeleton";

type Strategy = "replace" | "refresh" | "append";
const EMPTY_FEED: Feed = { items: [], total: 0, offset: 0, limit: 24, revision: -1, last_checked_at: null, last_success_at: null, sources: [] };

export function NewsPortal({ initial, initialNow }: { initial: Feed | null; initialNow: number }) {
  const [feed, setFeed] = useState(initial || EMPTY_FEED);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(!initial);
  const [connected, setConnected] = useState(false);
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
    stream.onopen = () => setConnected(true);
    stream.onerror = () => setConnected(false);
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
  const status = error ? "Sem conexão" : state === "stale" ? "Dados desatualizados" : state === "partial" ? "Atualização parcial" : state === "pending" ? "Aguardando notícias" : connected ? "Atualização ao vivo" : "Atualização periódica";
  const clear = () => { setSource(""); setQuery(""); setSearch(""); };

  return <>
    <header className="site-header">
      <div className="header-inner">
        <Brand />
        <nav className="desktop-nav" aria-label="Navegação principal">
          <a className="nav-active" href="#noticias">Últimas notícias</a>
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
      <section className="intro">
        <div>
          <p className="eyebrow"><span className="live-dot"/><span>O mundo dos games em um só lugar</span></p>
          <h1>Seu próximo <span>play.</span></h1>
          <p className="intro-copy">As últimas notícias de games, de quem entende do assunto. Leia diretamente na fonte.</p>
        </div>
        <div className="status-panel">
          <span className={`status-line ${error || state === "stale" ? "status-warning" : ""}`}><Activity size={16}/>{status}</span>
          <span className="status-time">{feed.last_success_at ? `Última coleta: ${formatDate(feed.last_success_at, true)}` : "Nenhuma coleta concluída"}</span>
        </div>
      </section>
      <div className="section-toolbar">
        <div className="section-title"><h2>{filtered ? "Resultados" : "Últimas notícias"}</h2><span className="results-count">{feed.total} {feed.total === 1 ? "notícia" : "notícias"}</span></div>
        <Button variant="ghost" aria-label="Atualizar notícias" className="refresh-button" disabled={busy} onClick={() => void load("replace")}><RefreshCw size={16} className={busy ? "animate-spin" : ""}/> <span>Atualizar</span></Button>
      </div>
      <div className="filter-bar" aria-label="Filtrar por fonte">
        <span className="filter-label"><Filter size={15}/> Fontes</span>
        <div className="filter-list">
          <button type="button" className={`filter-pill ${!source ? "selected" : ""}`} aria-pressed={!source} onClick={() => setSource("")}>Todas</button>
          {enabled.map((item) => <button key={item.id} type="button" className={`filter-pill ${source === item.id ? "selected" : ""}`} aria-pressed={source === item.id} onClick={() => setSource(item.id)}>{item.name}</button>)}
        </div>
      </div>
      {filtered && <div className="applied-filters"><span>{activeSource ? activeSource.name : "Todas as fontes"}{search ? ` · “${search}”` : ""}</span><Button variant="ghost" onClick={clear}><X size={14}/> Limpar filtros</Button></div>}
      {(error || state === "stale" || state === "partial") && <div className="notice" role="status"><CircleAlert size={18}/><span>{error ? "Não foi possível atualizar as notícias. As últimas notícias disponíveis foram preservadas." : state === "stale" ? "A última coleta bem-sucedida ocorreu há mais de 30 minutos." : "Algumas fontes não responderam à última coleta. As notícias anteriores foram preservadas."}</span>{error && <Button variant="outline" onClick={() => void load("replace")}>Tentar novamente</Button>}</div>}
      {busy && feed.items.length === 0 ? <FeedSkeleton /> : feed.items.length ? <>
        <section aria-label="Mosaico de notícias" className="mosaic" aria-busy={busy}>
          {feed.items.map((article, index) => <ArticleCard key={article.id} article={article} featured={!filtered && index === 0 && feed.items.length >= 3} compact={!filtered && (index === 1 || index === 2) && feed.items.length >= 3}/>)}
        </section>
        {feed.items.length < feed.total && <div className="load-more"><Button variant="outline" disabled={busy} onClick={() => void load("append", feed.items.length)}>{busy ? "Carregando..." : "Carregar mais"}<ArrowDown size={16}/></Button></div>}
      </> : <section className="empty-state" aria-live="polite">
        <div className="empty-symbol">{filtered ? <Search size={34}/> : <Radio size={34}/>}</div>
        <h3>{filtered ? "Nenhuma notícia encontrada" : "O feed está sendo preparado"}</h3>
        <p>{filtered ? "Tente outro termo ou selecione todas as fontes." : "As notícias aparecerão aqui após a primeira coleta bem-sucedida."}</p>
        <Button variant="outline" onClick={filtered ? clear : () => void load("replace")}>{filtered ? "Limpar filtros" : "Verificar novamente"}</Button>
      </section>}
      <section className="sources-section" id="fontes">
        <div className="section-title"><h2><Globe size={21}/> Fontes do Playfeed</h2></div>
        <div className="source-list">
          {enabled.map((item) => <div key={item.id} className="source-box">
            <div className="source-avatar">{item.name[0]}</div>
            <div className="source-info"><a href={item.homepage} target="_blank" rel="noopener noreferrer">{item.name} <ArrowUpRight size={14}/></a><span className={item.last_error ? "source-error" : ""}>{item.last_error ? "Falha na última coleta" : item.last_success_at ? "Coleta bem-sucedida" : "Aguardando coleta"}</span></div>
            <span className="source-lang">{item.language === "pt-BR" ? "PT" : "EN"}</span>
          </div>)}
          {!enabled.length && <p className="text-zinc-400 text-sm">Fontes indisponíveis no momento.</p>}
        </div>
      </section>
    </main>
    <footer className="site-footer">
      <div className="footer-inner"><Brand footer/><p>As notícias pertencem aos respectivos portais. O Playfeed direciona você às publicações originais.</p><a href="#noticias">Voltar ao topo ↑</a></div>
    </footer>
  </>;
}

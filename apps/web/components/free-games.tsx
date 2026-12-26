"use client";

import { ArrowUpRight, ChevronDown, ChevronUp, Gamepad2, Gift, ShoppingBag, Monitor } from "lucide-react";
import { useEffect, useState } from "react";
import type { GiveawayFeed } from "@playfeed/contracts";
import { Select } from "./ui/select";
import { Skeleton } from "./ui/skeleton";

const MAIN_STORES = ["Steam", "Epic Games", "GOG"];
const MAX_AGE = 24 * 60 * 60 * 1000;
const PREVIEW = 5;
const dateFormatter = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", timeZone: "UTC" });

export function FreeGames({ initial, initialNow }: { initial: GiveawayFeed | null; initialNow: number }) {
  const [feed, setFeed] = useState(initial);
  const [now, setNow] = useState(initialNow);
  const [error, setError] = useState(false);
  const [store, setStore] = useState("all");
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    let controller: AbortController | null = null;
    const refresh = async () => {
      if (controller) return;
      controller = new AbortController();
      const active = controller;
      setNow(Date.now());
      try {
        const response = await fetch("/api/giveaways", { cache: "no-store", signal: active.signal });
        if (!response.ok) throw new Error("Offers unavailable");
        const value = await response.json() as GiveawayFeed;
        if (!active.signal.aborted) { setFeed(value); setError(false); }
      } catch {
        if (!active.signal.aborted) setError(true);
      } finally {
        if (controller === active) controller = null;
      }
    };
    if (!initial?.last_success_at) void refresh();
    const timer = window.setInterval(refresh, 60_000);
    const visible = () => { if (document.visibilityState === "visible") void refresh(); };
    document.addEventListener("visibilitychange", visible);
    return () => { controller?.abort(); window.clearInterval(timer); document.removeEventListener("visibilitychange", visible); };
  }, [initial]);

  const stale = Boolean(feed?.stale || (feed?.last_success_at && now - Date.parse(feed.last_success_at) > MAX_AGE));
  const available = stale ? [] : (feed?.items || []).filter((item) => !item.ends_at || Date.parse(item.ends_at) > now);
  const stores = [...new Set([...MAIN_STORES, ...available.flatMap((item) => item.platforms), ...(store !== "all" ? [store] : [])])];
  const filtered = available.filter((item) => store === "all" || item.platforms.includes(store));
  const unavailable = error || feed?.last_error || stale;
  const pending = !feed?.last_success_at && !unavailable;
  const items = expanded ? filtered : filtered.slice(0, PREVIEW);

  return <section className="free-games" id="jogos-gratis" aria-labelledby="free-games-title">
    <div className="sidebar-heading"><div className="sidebar-heading-mark"><Gift size={19}/></div><h2 id="free-games-title">Jogos grátis</h2></div>
    <Select label="Filtrar jogos por loja" value={store} onValueChange={(value) => { setStore(value); setExpanded(false); }}
      options={[{value:"all", label:"Todas as lojas"}, ...stores.map((value) => ({value, label:value}))]} className="store-select"/>
    {unavailable && <p className="offers-status" role="status">{available.length ? "Não foi possível atualizar. Exibindo ofertas da última coleta." : "Ofertas temporariamente indisponíveis."}</p>}
    {pending ? <div className="offer-skeletons" role="status" aria-label="Carregando jogos grátis">{Array.from({length:3}, (_, i) => <Skeleton key={i} className="h-14 w-full"/>)}</div> :
      items.length ? <ul className="offer-list">{items.map((offer) => <li key={offer.id}>
        <a className="offer-link" href={offer.url} target="_blank" rel="noopener noreferrer" data-testid="free-game">
          <span className="offer-icon" data-store={offer.platforms[0]} aria-hidden="true">{offer.platforms.includes("Steam") ? <Monitor size={20}/> : offer.platforms.includes("Epic Games") ? <Gamepad2 size={20}/> : <ShoppingBag size={20}/>}</span>
          <span className="offer-copy"><strong>{offer.title}</strong><span className="offer-platform">{offer.platforms.join(" · ")}</span>{offer.ends_at && <span className="offer-date">Até {dateFormatter.format(new Date(offer.ends_at))}</span>}</span>
          <span className="offer-trailing"><span>Grátis</span><ArrowUpRight size={14} aria-hidden="true"/></span>
        </a>
      </li>)}</ul> : !unavailable || available.length > 0 ? <p className="offers-status">Nenhuma oferta gratuita ativa{store !== "all" ? ` em ${store}` : ""} no momento.</p> : null}
    {filtered.length > PREVIEW && <button type="button" className="offer-more" onClick={() => setExpanded((value) => !value)} aria-expanded={expanded}>{expanded ? "Mostrar menos" : `Ver todas as ${filtered.length} ofertas`}{expanded ? <ChevronUp size={15}/> : <ChevronDown size={15}/>}</button>}
    <div className="offer-attribution"><span>Fonte: <a href="https://www.gamerpower.com/" target="_blank" rel="noopener noreferrer">GamerPower <ArrowUpRight size={11}/></a></span><span>Consulte validade e condições no link.</span></div>
  </section>;
}

export function AdSlot() {
  return <section className="ad-slot" aria-label="Espaço reservado para publicidade">
    <span>Publicidade</span>
  </section>;
}

"use client";

import { ArrowUpRight, Gift, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import type { Giveaway, GiveawayFeed } from "@playfeed/contracts";
import { formatDate } from "@/lib/feed";
import { useGiveaways } from "@/lib/use-giveaways";
import { filterGiveaways } from "@/lib/giveaways";
import { AdSlot, OfferAttribution, OfferExpiry, OfferIcon, OfferStatus, StoreSelect } from "./giveaway-ui";
import { SiteHeader, SiteFooter, SearchField } from "./site-shell";
import { Button } from "./ui/button";
import { Skeleton } from "./ui/skeleton";
import { BackToTop } from "./back-to-top";

function GameCard({ offer }: { offer: Giveaway }) {
  return <a href={offer.url} target="_blank" rel="noopener noreferrer" className="game-card news-card" data-testid="free-game">
    <div className="game-card-top"><OfferIcon offer={offer} size={25}/><span className="game-free">Grátis</span></div>
    <div className="game-card-copy"><span className="offer-platform">{offer.platforms.join(" · ")}</span><h2>{offer.title}</h2><OfferExpiry offer={offer}/></div>
    <div className="game-card-action"><span>Ver oferta</span><ArrowUpRight size={17} aria-hidden="true"/></div>
  </a>;
}

export function GamesSkeleton() {
  return <div className="games-grid" role="status" aria-label="Carregando jogos grátis">
    {Array.from({length:6}, (_, i) => <div className="game-card game-card-skeleton" key={i}>
      <Skeleton className="h-12 w-12"/><Skeleton className="h-4 w-1/3"/><Skeleton className="h-6 w-full"/><Skeleton className="h-4 w-1/2"/>
    </div>)}
  </div>;
}

export function GamesPortal({ initial, initialNow }: { initial: GiveawayFeed | null; initialNow: number }) {
  const { feed, available, unavailable, pending } = useGiveaways(initial, initialNow);
  // Entering from the sticky home panel must begin at the top, not inherit its scroll offset.
  useEffect(() => { window.scrollTo({ top: 0, behavior: "instant" }); }, []);
  const [store, setStore] = useState("all");
  const [query, setQuery] = useState("");
  const items = filterGiveaways(available, store, query);
  const filtered = store !== "all" || Boolean(query.trim());
  const clear = () => { setStore("all"); setQuery(""); };

  return <>
    <SiteHeader active="games"><SearchField label="Buscar jogos grátis" value={query} onChange={setQuery}/></SiteHeader>
    <main className="site-main games-main" id="ofertas">
      <div className="update-row" aria-label="Horário da última atualização">
        <span>Última atualização {feed?.last_success_at ? <time dateTime={feed.last_success_at}>{formatDate(feed.last_success_at, true)}</time> : "— aguardando coleta"}</span>
      </div>
      <div className="games-layout">
        <div className="games-content">
          <div className="section-toolbar games-toolbar">
            <div className="section-title">
              <h1>Jogos grátis</h1>
              {filtered && <Button variant="ghost" className="clear-filters" onClick={clear}><X size={14}/> Limpar filtros</Button>}
              {!pending && <span className="results-count">{items.length} {items.length === 1 ? "oferta" : "ofertas"}</span>}
            </div>
            <StoreSelect available={available} store={store} onChange={setStore} className="source-select"/>
          </div>
          <OfferStatus unavailable={unavailable} hasOffers={available.length > 0}/>
          {pending ? <GamesSkeleton/> : items.length > 0 ?
            <section className="games-grid" aria-label="Ofertas de jogos grátis">{items.map((offer) => <GameCard key={offer.id} offer={offer}/>)}</section> :
            <section className="empty-state" aria-live="polite">
              <div className="empty-symbol">{filtered ? <Search size={34}/> : <Gift size={34}/>}</div>
              <h2>{unavailable && !available.length ? "Ofertas indisponíveis" : filtered ? "Nenhuma oferta encontrada" : "Nenhuma oferta ativa"}</h2>
              <p>{unavailable && !available.length ? "A lista será atualizada assim que a coleta estiver disponível." : filtered ? "Tente outro título ou loja." : "Novas ofertas aparecerão aqui quando forem coletadas."}</p>
            </section>}
          <OfferAttribution/>
        </div>
        <aside className="feed-sidebar games-sidebar" aria-label="Publicidade"><AdSlot/></aside>
      </div>
    </main>
    <SiteFooter topHref="#ofertas">As ofertas são fornecidas pelo GamerPower. Verifique as condições e a disponibilidade na página de cada promoção.</SiteFooter>
    <BackToTop/>
  </>;
}

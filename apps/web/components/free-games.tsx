"use client";

import Link from "next/link";
import { ArrowRight, ArrowUpRight, ChevronDown, ChevronUp, Gift } from "lucide-react";
import { useState } from "react";
import type { GiveawayFeed } from "@playfeed/contracts";
import { useGiveaways } from "@/lib/use-giveaways";
import { filterGiveaways } from "@/lib/giveaways";
import { OfferAttribution, OfferExpiry, OfferIcon, OfferStatus, StoreSelect } from "./giveaway-ui";
import { Skeleton } from "./ui/skeleton";

const PREVIEW = 5;

export function FreeGames({ initial, initialNow }: { initial: GiveawayFeed | null; initialNow: number }) {
  const { available, unavailable, pending } = useGiveaways(initial, initialNow);
  const [store, setStore] = useState("all");
  const [expanded, setExpanded] = useState(false);
  const filtered = filterGiveaways(available, store);
  const items = expanded ? filtered : filtered.slice(0, PREVIEW);

  return <section className="free-games" id="jogos-gratis" aria-labelledby="free-games-title">
    <div className="sidebar-heading"><div className="sidebar-heading-mark"><Gift size={19}/></div><h2 id="free-games-title">Jogos grátis</h2></div>
    <StoreSelect available={available} store={store} onChange={(value) => { setStore(value); setExpanded(false); }} className="store-select"/>
    <OfferStatus unavailable={unavailable} hasOffers={available.length > 0}/>
    {pending ? <div className="offer-skeletons" role="status" aria-label="Carregando jogos grátis">{Array.from({length:3}, (_, i) => <Skeleton key={i} className="h-14 w-full"/>)}</div> :
      items.length ? <ul className="offer-list">{items.map((offer) => <li key={offer.id}>
        <a className="offer-link" href={offer.url} target="_blank" rel="noopener noreferrer" data-testid="free-game">
          <OfferIcon offer={offer}/>
          <span className="offer-copy"><strong>{offer.title}</strong><span className="offer-platform">{offer.platforms.join(" · ")}</span><OfferExpiry offer={offer}/></span>
          <span className="offer-trailing"><span>Grátis</span><ArrowUpRight size={14} aria-hidden="true"/></span>
        </a>
      </li>)}</ul> : !unavailable || available.length > 0 ? <p className="offers-status">Nenhuma oferta gratuita ativa{store !== "all" ? ` em ${store}` : ""} no momento.</p> : null}
    {filtered.length > PREVIEW && <button type="button" className="offer-more" onClick={() => setExpanded((value) => !value)} aria-expanded={expanded}>{expanded ? "Mostrar menos" : `Ver todas as ${filtered.length} ofertas`}{expanded ? <ChevronUp size={15}/> : <ChevronDown size={15}/>}</button>}
    <Link className="offer-page-link" href="/jogos-gratis">Explorar jogos grátis <ArrowRight size={15} aria-hidden="true"/></Link>
    <OfferAttribution/>
  </section>;
}

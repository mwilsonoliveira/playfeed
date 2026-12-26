"use client";

import Link from "next/link";
import { ArrowRight, ArrowUpRight, Gift } from "lucide-react";
import { useState } from "react";
import type { GiveawayFeed } from "@playfeed/contracts";
import { useGiveaways } from "@/lib/use-giveaways";
import { filterGiveaways } from "@/lib/giveaways";
import { OfferAttribution, OfferExpiry, OfferIcon, OfferStatus, StoreSelect } from "./giveaway-ui";
import { Skeleton } from "./ui/skeleton";

const PREVIEW = 3;

export function FreeGames({ initial, initialNow }: { initial: GiveawayFeed | null; initialNow: number }) {
  const { available, unavailable, pending } = useGiveaways(initial, initialNow);
  const [store, setStore] = useState("all");
  const items = filterGiveaways(available, store).slice(0, PREVIEW);

  return <section className="free-games" id="jogos-gratis" aria-labelledby="free-games-title">
    <div className="sidebar-heading">
      <div className="sidebar-heading-mark"><Gift size={18}/></div>
      <h2 id="free-games-title">Jogos grátis</h2>
      <Link href="/jogos-gratis" className="offer-page-arrow" aria-label="Ver todos os jogos grátis" title="Ver todos os jogos grátis"><ArrowRight size={18} aria-hidden="true"/></Link>
    </div>
    <StoreSelect available={available} store={store} onChange={setStore} className="store-select"/>
    <OfferStatus unavailable={unavailable} hasOffers={available.length > 0}/>
    {pending ? <div className="offer-skeletons" role="status" aria-label="Carregando jogos grátis">{Array.from({length:3}, (_, i) => <Skeleton key={i} className="h-11 w-full"/>)}</div> :
      items.length ? <ul className="offer-list">{items.map((offer) => <li key={offer.id}>
        <a className="offer-link" href={offer.url} target="_blank" rel="noopener noreferrer" data-testid="free-game">
          <OfferIcon offer={offer} size={17}/>
          <span className="offer-copy"><strong title={offer.title}>{offer.title}</strong><span className="offer-details"><span className="offer-platform" title={offer.platforms.join(" · ")}>{offer.platforms.join(" · ")}</span><OfferExpiry offer={offer}/></span></span>
          <span className="offer-trailing"><span>Grátis</span><ArrowUpRight size={14} aria-hidden="true"/></span>
        </a>
      </li>)}</ul> : !unavailable || available.length > 0 ? <p className="offers-status">Nenhuma oferta gratuita ativa{store !== "all" ? ` em ${store}` : ""} no momento.</p> : null}
    <OfferAttribution/>
  </section>;
}

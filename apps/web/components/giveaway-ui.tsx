import { ArrowUpRight, Gamepad2, ShoppingBag, Monitor } from "lucide-react";
import type { Giveaway } from "@playfeed/contracts";
import { giveawayStores } from "@/lib/giveaways";
import { Select } from "./ui/select";

const dateFormatter = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", timeZone: "UTC" });

export function StoreSelect({ available, store, onChange, className = "" }: { available: Giveaway[]; store: string; onChange: (value: string) => void; className?: string }) {
  return <Select label="Filtrar jogos por loja" value={store} onValueChange={onChange}
    options={[{value:"all", label:"Todas as lojas"}, ...giveawayStores(available, store).map((value) => ({value, label:value}))]} className={className}/>;
}

export function OfferIcon({ offer, size = 20 }: { offer: Giveaway; size?: number }) {
  return <span className="offer-icon" data-store={offer.platforms[0]} aria-hidden="true">
    {offer.platforms.includes("Steam") ? <Monitor size={size}/> : offer.platforms.includes("Epic Games") ? <Gamepad2 size={size}/> : <ShoppingBag size={size}/>}
  </span>;
}

export function OfferExpiry({ offer }: { offer: Giveaway }) {
  return offer.ends_at ? <time className="offer-date" dateTime={offer.ends_at}>Até {dateFormatter.format(new Date(offer.ends_at))}</time> : null;
}

export function OfferAttribution() {
  return <div className="offer-attribution"><span>Fonte: <a href="https://www.gamerpower.com/" target="_blank" rel="noopener noreferrer">GamerPower <ArrowUpRight size={11}/></a></span><span>Consulte validade e condições no link.</span></div>;
}

export function OfferStatus({ unavailable, hasOffers }: { unavailable: boolean; hasOffers: boolean }) {
  return unavailable ? <p className="offers-status" role="status">{hasOffers ? "Não foi possível atualizar. Exibindo ofertas da última coleta." : "Ofertas temporariamente indisponíveis."}</p> : null;
}

export function AdSlot() {
  return <section className="ad-slot" aria-label="Espaço reservado para publicidade">
    <span>Publicidade</span>
  </section>;
}

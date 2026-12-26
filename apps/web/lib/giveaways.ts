import type { Giveaway } from "@playfeed/contracts";

const MAIN_STORES = ["Steam", "Epic Games", "GOG"];

export function giveawayStores(available: Giveaway[], store: string) {
  return [...new Set([...MAIN_STORES, ...available.flatMap((item) => item.platforms), ...(store !== "all" ? [store] : [])])];
}

export function filterGiveaways(available: Giveaway[], store: string, search = "") {
  const term = search.trim().toLocaleLowerCase("pt-BR");
  return available.filter((item) => (store === "all" || item.platforms.includes(store)) &&
    (!term || [item.title, ...item.platforms].some((value) => value.toLocaleLowerCase("pt-BR").includes(term))));
}

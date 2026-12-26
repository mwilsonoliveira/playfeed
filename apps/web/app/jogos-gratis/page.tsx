import type { Metadata } from "next";
import { initialGiveaways } from "@/lib/server-api";
import { GamesPortal } from "@/components/games-portal";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Jogos grátis — Playfeed",
  description: "Ofertas ativas de jogos grátis na Steam, Epic Games, GOG e outras lojas.",
};

export default async function GamesPage() {
  const offers = await initialGiveaways();
  // Timestamp created on the server and serialized for hydration.
  // eslint-disable-next-line react-hooks/purity
  return <GamesPortal initial={offers} initialNow={Date.now()}/>;
}

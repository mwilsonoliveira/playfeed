import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Playfeed — Notícias de games",
  description: "As últimas notícias de games em um só lugar. Acompanhe os portais e leia diretamente na fonte.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="pt-BR" data-scroll-behavior="smooth"><body>{children}</body></html>;
}

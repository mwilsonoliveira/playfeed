import Link from "next/link";
import { ArrowLeft, ArrowRight } from "lucide-react";
import type { ReactNode } from "react";
import { SiteFooter, SiteHeader } from "./site-shell";

export const LEGAL_UPDATED_AT = "2026-12-26";

export function LegalPage({ title, intro, children, other }: { title: string; intro: string; children: ReactNode; other: { href: string; label: string } }) {
  return <>
    <SiteHeader/>
    <main className="legal-main" id="conteudo">
      <Link href="/" className="legal-back"><ArrowLeft size={16} aria-hidden="true"/> Voltar às notícias</Link>
      <div className="legal-heading">
        <h1>{title}</h1>
        <p className="legal-updated">Última atualização: <time dateTime={LEGAL_UPDATED_AT}>26 de dezembro de 2026</time></p>
      </div>
      <p className="legal-intro">{intro}</p>
      {children}
      <Link className="legal-cross-link" href={other.href}>{other.label} <ArrowRight size={16} aria-hidden="true"/></Link>
    </main>
    <SiteFooter topHref="#conteudo">Playfeed — agregador independente de notícias de games.</SiteFooter>
  </>;
}

export function LegalSection({ title, children }: { title: string; children: ReactNode }) {
  return <section className="legal-section"><h2>{title}</h2>{children}</section>;
}

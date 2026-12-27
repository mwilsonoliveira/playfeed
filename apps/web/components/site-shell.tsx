import Link from "next/link";
import { Search, X } from "lucide-react";
import type { ReactNode } from "react";
import { Brand } from "./brand";

export function SiteHeader({ active, children }: { active?: "news" | "games"; children?: ReactNode }) {
  return <header className="site-header">
    <div className="header-inner">
      <Brand/>
      <nav className="desktop-nav" aria-label="Navegação principal">
        <Link className={active === "news" ? "nav-active" : undefined} aria-current={active === "news" ? "page" : undefined} href="/#noticias">Últimas notícias</Link>
        <Link className={active === "games" ? "nav-active" : undefined} aria-current={active === "games" ? "page" : undefined} href="/jogos-gratis">Jogos grátis</Link>
        <Link href="/#fontes">Fontes</Link>
      </nav>
      {children}
    </div>
  </header>;
}

export function SearchField({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label className="search-field">
    <Search size={18} aria-hidden="true"/>
    <input aria-label={label} placeholder={label + "..."} value={value} maxLength={150} onChange={(event) => onChange(event.target.value)}/>
    {value && <button type="button" aria-label="Limpar busca" onClick={() => onChange("")}><X size={15}/></button>}
  </label>;
}

export function SiteFooter({ children, topHref }: { children: ReactNode; topHref: string }) {
  return <footer className="site-footer">
    <div className="footer-inner">
      <Brand footer/>
      <div className="footer-copy">
        <p>{children}</p>
        <nav className="footer-legal" aria-label="Informações legais">
          <Link href="/politica-de-privacidade">Política de Privacidade</Link>
          <Link href="/termos">Termos de Uso</Link>
        </nav>
      </div>
      <a className="footer-top" href={topHref}>Voltar ao topo ↑</a>
    </div>
  </footer>;
}

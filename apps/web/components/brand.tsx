import Link from "next/link";
import { Play } from "lucide-react";

export function Brand({ footer = false }: { footer?: boolean }) {
  return <Link href="/" aria-label="Playfeed, página inicial" className={"brand " + (footer ? "brand-small" : "")}>
    <span className="brand-mark" aria-hidden="true"><Play size={21} fill="currentColor" strokeWidth={0}/><span /></span>
    <span>play<span className="brand-accent">feed</span><span className="brand-dot">.</span></span>
  </Link>;
}

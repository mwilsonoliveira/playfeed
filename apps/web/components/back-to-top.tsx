"use client";

import { ArrowUp } from "lucide-react";
import { useEffect, useState } from "react";

export function BackToTop() {
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const update = () => setVisible(window.scrollY > 40);
    window.addEventListener("scroll", update, { passive: true });
    const frame = window.requestAnimationFrame(update);
    return () => { window.removeEventListener("scroll", update); window.cancelAnimationFrame(frame); };
  }, []);
  return visible ? <button type="button" className="back-to-top" aria-label="Voltar ao topo"
    onClick={() => window.scrollTo({ top: 0, behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth" })}>
    <ArrowUp size={22}/>
  </button> : null;
}

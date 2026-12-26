"use client";

/* eslint-disable @next/next/no-img-element -- API supplies cached WebP variants. */

import { useCallback, useState } from "react";
import type { Article } from "@playfeed/contracts";
import { cn } from "@/lib/utils";

export function ProgressiveImage({ article, variant = "card", eager = false }: {
  article: Article; variant?: "card" | "hero"; eager?: boolean;
}) {
  const [previewLoaded, setPreviewLoaded] = useState(false);
  const [fullLoaded, setFullLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const fullRef = useCallback((node: HTMLImageElement | null) => {
    if (node?.complete && node.naturalWidth > 0) setFullLoaded(true);
  }, []);
  const lowRef = useCallback((node: HTMLImageElement | null) => {
    if (node?.complete && node.naturalWidth > 0) setPreviewLoaded(true);
  }, []);
  if (!article.image_url) return null;
  const path = `/api/images/${article.id}`;
  const loading = eager ? "eager" : "lazy";

  return <div className={cn("progressive-image", fullLoaded && "image-ready")} aria-hidden="true">
    <img className={cn("progressive-low", previewLoaded && "preview-ready")}
      ref={lowRef} src={`${path}/low`} alt="" loading={loading} decoding="async"
      onLoad={() => setPreviewLoaded(true)} />
    {!failed && <img className="progressive-full" ref={fullRef} src={`${path}/${variant}`}
      alt="" loading={loading} decoding="async" fetchPriority={eager ? "high" : "auto"}
      onLoad={() => setFullLoaded(true)} onError={() => setFailed(true)} />}
  </div>;
}

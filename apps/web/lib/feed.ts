import type { Feed } from "@playfeed/contracts";

export const PAGE_SIZE = 24;

export function queryString(q: string, source: string, offset = 0) {
  const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
  if (q.trim()) params.set("q", q.trim());
  if (source) params.set("source", source);
  return params.toString();
}

export function formatDate(value: string | null, withTime = false) {
  if (!value) return "Ainda não sincronizado";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Data indisponível";
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit", month: "short", year: "numeric",
    ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}),
    timeZone: "America/Sao_Paulo",
  }).format(date);
}

export function mergePages(previous: Feed, next: Feed): Feed {
  if (previous.revision !== next.revision) return next;
  const articles = new Map(previous.items.map((article) => [article.id, article]));
  next.items.forEach((article) => articles.set(article.id, article));
  return { ...next, offset: 0, items: [...articles.values()] };
}

export function freshness(feed: Feed | null, now: number) {
  if (!feed?.last_success_at) return "pending";
  if (now - Date.parse(feed.last_success_at) > 30 * 60 * 1000) return "stale";
  if (feed.sources.some((source) => source.enabled && source.last_error)) return "partial";
  return "fresh";
}

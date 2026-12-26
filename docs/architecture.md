# Architecture

```mermaid
flowchart LR
    RSS[Publisher RSS / Atom / news sitemap] --> Worker[FastAPI scheduled collector]
    Worker --> DB[(SQLite WAL)]
    Worker --> Cache[(Thumbnail cache WebP)]
    API --> Cache
    DB --> API[FastAPI read API + SSE]
    API --> SSR[Next.js Server Components]
    API --> Proxy[Next.js same-origin route handlers]
    SSR --> Browser[Carousel and news mosaic]
    Proxy --> Browser
```

Next.js handles initial rendering, streaming loading and responsive UI; read API stays internal in Docker. Ingesting and serving requests are independent. The collector makes bounded sequential requests in configured Brazilian-first priority order and saves compact metadata to a persistent volume. The exact-title winner is selected at query time before paging/search/filter, and alternate rows remain stored. No article page fetching, no fake content. The image API only resolves stored article IDs to allow-listed publisher feed images, generates three WebP variants, and caches them on the same volume. The browser progressively decodes the thumbnails. The browser uses a same-origin SSE stream plus periodic fallback, so CORS and websocket infrastructure are unnecessary.

## Deployment
Local dev: Node, Python and two processes under turbo. Container deployment: `docker compose up --build`; web :3000 and internal API :8000; single API replica, persistent volume. A production host needs HTTPS/reverse proxy, persistent storage, uninterrupted process and monitoring; proxy must allow streamed responses. Verify publishers' terms and allowed thumbnail use before launch. Never point multiple API replicas at separate databases. Graduate to Postgres and a separate scheduler with distributed locking when needed.

## Source review
See `apps/api/sources.json` for priority order and individual permissions. The latest development smoke (2026-12-26) confirmed news from Adrenaline, Flow Games, G1 Games, Omelete Games (official news sitemap, not page scraping), Canaltech Games (general RSS filtered to Games because category RSS was stale), GameVício, GameBlast, ND Games, PlayStation Blog Brasil, Xbox Wire Brasil, Gematsu and Rock Paper Shotgun. IGN Brasil has a known feed (HTTP 403 in this environment); Voxl has no confirmed reachable structured feed and remains disabled at priority 6. No blocks are bypassed. Availability and terms can change. Thumbnail flags are for local development; review permission before production deployment. See [verification](verification.md).


## Quality gates
`pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build`, and optional `pnpm test:e2e`. See README for setup.

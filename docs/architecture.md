# Architecture

```mermaid
flowchart LR
    RSS[Publisher RSS / Atom / news sitemap] --> Worker[FastAPI scheduled collector]
    Worker --> DB[(SQLite WAL)]
    Offers[GamerPower public JSON API] --> OfferWorker[Independent giveaway worker]
    OfferWorker --> DB
    Worker --> Cache[(Thumbnail cache WebP)]
    API --> Cache
    DB --> API[FastAPI read API + SSE]
    API --> SSR[Next.js Server Components]
    API --> Proxy[Next.js same-origin route handlers]
    SSR --> Browser[Carousel, editorial feed, mosaic and offers]
    Proxy --> Browser
```

Next.js handles initial rendering, streaming loading and responsive UI; read API stays internal in Docker. Ingesting and serving requests are independent. The collector makes bounded sequential requests in configured Brazilian-first priority order and saves compact metadata to a persistent volume. The exact-title winner is selected at query time before paging/search/filter, and alternate rows remain stored. No article page fetching, no fake content. The image API only resolves stored article IDs to allow-listed publisher feed images, generates three WebP variants, and caches them on the same volume. The browser progressively decodes the thumbnails. The browser uses a same-origin SSE stream plus periodic fallback, so CORS and websocket infrastructure are unnecessary. On the home, the single stream triggers independent reads for global unfiltered highlights (first six) and the filtered/paginated list. Filter changes do not replace or hide the carousel.

## Independent giveaway snapshot

The second scheduled coroutine refreshes the fixed public GamerPower JSON API independently of news collection, preserving the last validated successful snapshot in a singleton SQLite table. A visitor never triggers upstream collection. Read-only /v1/giveaways and same-origin Next proxy expose valid, nonexpired offers; failures are signaled, and snapshots older than 24h are suppressed. The home sidebar and dedicated /jogos-gratis route share the same client refresh hook and cached backend snapshot; both poll separately from SSE and link to GamerPower with attribution. The dedicated route is server-initialized, with local search and store filters. The home preview shows the newest six active offers (or fewer when unavailable), without store filtering, and links to the dedicated directory via a text link after the list. The ad remains first in a desktop sidebar without nested scroll; a ResizeObserver measures the full column so sticky positioning is enabled only when it fits below the header. Short viewports and mobile use normal page flow. The shared primary navigation links only to news and the dedicated games page; the news source filter and publisher links remain. The ad space is purely reserved layout. Existing news metadata migration now also backfills compact feed-provided excerpts, never article bodies.

## Deployment
Local dev: Node, Python and two processes under turbo. Container deployment: `docker compose up --build`; web :3000 and internal API :8000; single API replica, persistent volume. A production host needs HTTPS/reverse proxy, persistent storage, uninterrupted process and monitoring; proxy must allow streamed responses. Respect publisher terms, explicit restrictions and the operator-selected thumbnail policy. Never point multiple API replicas at separate databases. Graduate to Postgres and a separate scheduler with distributed locking when needed.

## Source review
See `apps/api/sources.json` for priority order and individual permissions. The latest development smoke (2026-12-26) confirmed news from Adrenaline, Flow Games, G1 Games, Omelete Games (official news sitemap, not page scraping), Canaltech Games (general RSS filtered to Games because category RSS was stale), GameVício, GameBlast, ND Games, PlayStation Blog Brasil, Xbox Wire Brasil, Gematsu and Rock Paper Shotgun. IGN Brasil has a known feed (HTTP 403 in this environment); Voxl has no confirmed reachable structured feed and remains disabled at priority 6. No blocks are bypassed. Availability and terms can change. Thumbnail flags define technical source opt-in; the operator explicitly selected publisher-feed mode for production, with attribution and no inference of third-party license (spec 010). See [verification](verification.md).


## Quality gates
`pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build`, and optional `pnpm test:e2e`. See README for setup.

## Low-cost cloud profile (spec 007 / ADR 0002)

```mermaid
flowchart LR
    Publishers[RSS / Atom / Sitemap] --> Job[GitHub Actions every 15 min]
    GamerPower --> Job
    Job -->|database-scoped write token| Turso[(Turso Cloud libSQL)]
    Turso -->|database-scoped read-only token| Render[Render Free · FastAPI]
    Render --> Vercel[Vercel Next.js]
    Vercel --> Browser
```

Local SQLite WAL and local startup scheduler remain available; production on Render uses the same SQL model through the libSQL HTTP pipeline, without a local database file. Scheduled collection runs serially under GitHub Actions concurrency, with no public mutation endpoint. The schema-version table replaces cloud-incompatible PRAGMAs; indexed exact titles and stored Unicode-casefolded search values preserve existing behavior. A 15s shared revision cache and bounded 30s first-page content cache limit repeated expensive database reads. Render can suspend after 15 minutes without inbound traffic; wake-ups can be slow. Its image cache is disposable; thumbnail serving follows the owner-approved publisher-feed policy (spec 010), with reviewed-only mode available and a fallback for missing or rejected images. See README for secret setup and deployment sequence.

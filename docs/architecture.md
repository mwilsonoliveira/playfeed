# Architecture

```mermaid
flowchart LR
    RSS[Approved publisher feeds] --> Worker[FastAPI scheduled collector]
    Worker --> DB[(SQLite WAL)]
    DB --> API[FastAPI read API + SSE]
    API --> SSR[Next.js Server Components]
    API --> Proxy[Next.js same-origin route handlers]
    SSR --> Browser[News mosaic]
    Proxy --> Browser
```

Next.js handles initial rendering, streaming loading and responsive UI; read API stays internal in Docker. Ingesting and serving requests are independent. The collector makes bounded concurrent feed requests and saves compact metadata to a persistent volume. No article page fetching, no fake content. The browser uses a same-origin SSE stream plus periodic fallback, so CORS and websocket infrastructure are unnecessary.

## Deployment
Local dev: Node, Python and two processes under turbo. Container deployment: `docker compose up --build`; web :3000 and internal API :8000; single API replica, persistent volume. A production host needs HTTPS/reverse proxy, persistent storage, uninterrupted process and monitoring; proxy must allow streamed responses. Verify publishers' terms and allowed thumbnail use before launch. Never point multiple API replicas at separate databases. Graduate to Postgres and a separate scheduler with distributed locking when needed.

## Source review
See `apps/api/sources.json`. These public RSS endpoints were reachable at development time: PlayStation Blog Brasil, Xbox Wire Brasil, Gematsu, Rock Paper Shotgun. Availability and terms can change. The enabled flags are for development; confirm terms for production, disable any source that should not be included. Title, source, date and link only by default; images must be explicitly approved. Do not fetch article bodies or bypass publisher restrictions.

## Quality gates
`pnpm lint`, `pnpm typecheck`, `pnpm test`, `pnpm build`, and optional `pnpm test:e2e`. See README for setup.

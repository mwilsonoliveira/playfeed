# ADR 0001 — Next + FastAPI in Turborepo
Status: accepted for MVP

Use Next App Router and TypeScript for SSR and interactive news mosaic, pnpm workspaces/Turborepo for orchestration, Tailwind and shadcn-style accessible primitives for UI; use FastAPI with a Python worker for feeds. Prefer simple HTTP and SSE over WebSocket: update signals flow server-to-client only, and automatic reconnect is built into EventSource. Persist a local SQLite WAL database for inexpensive single-instance deployment and deterministic tests. Use PostgreSQL and an independent worker with a distributed lock at multi-replica scale. Tradeoff: two runtimes but clear service boundaries; SQLite is not a multi-host database. No hosted dependency or paid API required for MVP.

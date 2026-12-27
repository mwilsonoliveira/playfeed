# Playfeed 2.0 — agent instructions

## Spec-driven development (mandatory)
1. Read the spec index `docs/specs/README.md`, active specs, `docs/architecture.md` and relevant ADRs before editing.
2. For every new feature, add/update a numbered spec with scope, behavior, acceptance criteria, edge cases and test plan **before** implementation; update `docs/specs/README.md`.
3. Implement small, reviewable changes; add tests mapped to acceptance criteria. Run quality gates, update documentation/traceability, report actual verification and any gaps.
4. Never silently relax accepted requirements or redefine API contracts. A material architecture change needs an ADR.

## Boundaries
- `apps/web`: Next.js + TypeScript, App Router, presentation and same-origin proxies. Shared API contract in `packages/contracts`.
- `apps/api`: FastAPI, SQLite local / Turso Cloud libSQL persistence, RSS/Atom/news-sitemap ingestion, scheduler, SSE. All news source endpoints belong in `sources.json`, versioned. The separately specified GamerPower public JSON API endpoint is fixed in the independent giveaway worker.
- Prefer explicit types, server components for initial data and small client components for interaction. Preserve accessibility, mobile responsiveness and error/loading states.
- News ingestion uses only public structured publisher XML; link to publisher. Excerpts must be limited publisher-supplied descriptions/summary, as in spec 004. No article bodies, paywall bypass, arbitrary URL fetch endpoints, fabricated headlines, or article-page scraping. Thumbnail use is source-level opt-in with an explicit HTTPS host allowlist. The operator approved publisher-feed mode for production (spec 010) and assumes responsibility for authorization of use; reviewed-only remains the default in other deployments. Attribute sources and available credits; never claim an unverified license or bypass an express publisher restriction. Honor legitimate correction/removal requests. Never disable TLS verification.
- Secrets and data files are local/deploy config, never committed. Do not run tests against production databases or external feeds.
- Use pnpm/Turborepo for web, Python 3.12+ for API. Commands in README. Do not commit generated build artifacts.

- Cloud deployment: spec 007 / ADR 0002; GitHub collector owns the write token, Render API uses read-only token. Never store or log cloud credentials, run integration tests against production, or bypass the configured thumbnail policy and source host restrictions.

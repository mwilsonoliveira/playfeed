# 011 — Simplified navigation and six-game preview

## Scope and acceptance

- **PREVIEW-01** Remove only the Fontes entry from the shared primary navigation on all pages (desktop and mobile). Keep Últimas notícias, Jogos grátis, news source filtering and the compact list of publisher links at the bottom of the home page.
- **PREVIEW-02** Show the first six active offers in the home Jogos grátis card, in the existing newest-first order, or all available offers if fewer than six exist. No store selector or header-arrow action in this card. Keep titles, platform, expiration, external offer links, attribution and all existing refresh, failure, stale and expiry semantics. Show six skeleton rows when loading; never fabricate offers to fill the list.
- **PREVIEW-03** A visible text link "Ver mais" after the offers (before provider attribution) navigates in the same tab to `/jogos-gratis`. Keep it reachable for loading, empty and unavailable states. Provide an accessible descriptive name including the visible text. Preserve the dedicated page's complete listing, search and store filter.
- **PREVIEW-04** Keep the reserved ad first and no nested scrollbar. The desktop sidebar is sticky below the header only when the actual ad + card height fits inside the available viewport (including bottom clearance); re-evaluate on resize or content change. Short viewports and tablet/mobile keep natural page flow so users can reach the sixth offer and the link. Preserve the dedicated page's existing ad layout.

## Test plan

Browser tests with synthetic offers verify six preview items in feed order, fewer than six and empty/failure states, absence of sidebar filtering/header arrow, accessible footer link navigation and no horizontal or nested scrolling. Verify navigation contains only the two required entries across home, games and legal routes; source filtering and publisher links still work. Verify the full eight-offer synthetic directory and its filter/search; check sticky behavior and access to the link at tall/short desktop and mobile sizes. Run lint, typecheck, unit tests, production build and Playwright.

## Supersedes

Spec 005's Fontes navigation entry and spec 006's three-item, store-filtered, header-arrow preview and fixed-height sticky condition. No API, schema, upstream provider, advertising or dependency change.

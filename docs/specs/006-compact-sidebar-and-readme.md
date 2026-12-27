# 006 — Compact sidebar and repository presentation

## Acceptance

- **SB-01** Home giveaway panel is a compact preview of at most three active offers matching the store selection. Include title, store, expiry when available, direct offer link, provider attribution, loading/empty/failure status. Use compact spacing, a two-line visual title limit (full title remains accessible), concise metadata and a three-row skeleton. No inline expansion: the dedicated page already lists all offers.
- **SB-02** Remove the lower "Explorar jogos grátis" button and inline expansion control. A small arrow in the panel header always links to /jogos-gratis, with a descriptive accessible name and keyboard focus. The navigation link and full directory remain unchanged.
- **SB-03** Keep the ad first. The desktop sidebar remains sticky below the header when the viewport is sufficiently tall (width >=901px, height >=720px); remove internal max-height and overflow scrolling. On shorter screens and tablet/mobile the column follows normal page flow so all content remains reachable by ordinary page scrolling. No clipping or hidden scrollbar workaround.
- **DOC-01** README presents the product, implemented capabilities, stack, architecture, quick start (Windows and Linux/macOS), local URLs, configuration, quality gates, project structure, spec-driven workflow and honest scope/production constraints. No invented deployment, license or passing CI badge.
- **SB-04** Browser tests verify three-item limit, store filter, failure and empty behavior, arrow navigation including when no offers are available, ad ordering, sticky positioning, absence of an internal scroll container and short/mobile flow. Existing tests remain; update prior preview/expansion expectations explicitly. Run lint, types, unit tests, build and browser checks.

## Out of scope
New providers, advertising integration, game-cover acquisition, backend/API changes, new dependencies, merge/deploy. The existing PR toward main should be updated instead of opening a duplicate.

Spec 011 supersedes the home preview size, store filtering, header link placement and sticky-fit behavior, and removes Fontes from the main navigation while preserving the publisher list.

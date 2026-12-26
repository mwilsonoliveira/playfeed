# MVP verification

Validation performed in development (2026-12-26):

| Gate | Result |
| --- | --- |
| Ruff + ESLint | Passed |
| TypeScript | Passed |
| Pytest | 21 passed |
| Vitest | 6 passed |
| Next.js production build | Passed |
| Playwright/Chromium | 4 passed, including same-page SSE and mobile viewport |
| Live ingestion smoke | 139 normalized headlines from all four configured sources (PlayStation Blog Brasil 10, Xbox Wire Brasil 9, Gematsu 20, Rock Paper Shotgun 100) |

Smoke database and browser fixtures were isolated and are not tracked. These checks verify the application, not publisher permission, future feed availability or production uptime.

## Acceptance coverage

- PF-01, PF-03: browser mosaic, links, pagination/filtering/search; API and database tests.
- PF-02: browser preserves visible headlines after temporary API failure; explicit loading and empty states.
- PF-04, ING-06: persistent revision generator and live browser update without navigation.
- PF-05, ING-01–05: RSS and Atom parsing, URL safety, size limit, dedup, source failure, disabled source, conditional GET, API tests and actual smoke.
- PF-06: browser mobile overflow, dates and freshness unit tests.
- PF-07: approved thumbnail flag + allow-listed hosts tested; default feeds use source art, not copied article images.

Docker and GitHub Actions execution in the actual deployment remain to be verified. This repo does not provision public hosting.

## BR sources & highlights (spec 003)

Validation performed in development (2026-12-26):

| Gate | Result |
| --- | --- |
| Ruff + ESLint | Passed |
| TypeScript | Passed |
| Pytest | 30 passed |
| Vitest | 6 passed |
| Next.js production build | Passed |
| Playwright/Chromium | 6 passed |
| Live ingestion | 464 normalized headlines, 461 visible after exact-title deduplication, from 12 sources |
| Live image smoke | All six featured images downloaded, resized and cached successfully |

Live ingestion counts before deduplication: Adrenaline 40, Flow Games 10, G1 Games 100, Omelete Games 123, Canaltech Games 7, GameVício 10, GameBlast 25, ND Games 10, PlayStation Blog 10, Xbox Wire Brasil 9, Gematsu 20, Rock Paper Shotgun 100. 448 records contained allow-listed image metadata. IGN Brasil returned HTTP 403 in this environment; its known feed remains configured for retry. Voxl returned 503 and no working structured feed was confirmed; it remains registered but disabled. Omelete uses its official news sitemap filtered to games; Canaltech uses the general RSS filtered to Games. A subsequent Xbox request returned 403, illustrating publisher availability can vary.

BR-01/02: ordered collection, exact-title priority, pagination, filters and migration tests.
BR-03/06: browser carousel navigation, automatic advance, reduced motion, favicon, scroll-to-top and mobile overflow.
BR-04/05: parser, image allowlist, size/type checks, cache, variants, browser progressive loading and live image smoke.
BR-07: all gates above; fixtures and temporary smoke data are excluded from version control.

The FastAPI test client emits a dependency deprecation warning (tests pass). Real image availability depends on publishers; use of thumbnails in production requires checking each publisher's permissions and terms. Docker and CI execution in the deployment environment remain unverified.

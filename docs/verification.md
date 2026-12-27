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

## Editorial layout and free games (spec 004)

Validation performed on 2026-12-26:

| Gate | Result |
| --- | --- |
| Ruff + ESLint | Passed |
| TypeScript | Passed |
| Pytest | 37 passed |
| Vitest | 6 passed |
| Next.js production build | Passed |
| Playwright/Chromium | 8 passed |
| Live giveaway API smoke | HTTP 200, 35 validated active offers; Steam, Epic Games, GOG, itch.io and other platforms/stores |
| Live news backfill | 465 stored articles, 341 with excerpts; 462 visible after exact-title deduplication |
| Visual inspection | 1440px desktop and 390px mobile, real publisher thumbnails and offer data; no horizontal mobile overflow or browser page errors |

ED-01–03: desktop/mobile browser tests cover removal of refresh/preview labels, Radix dropdown filter, four editorial rows before mosaic, right-hand thumbnails, unique news links, sidebar/ad placement, source links, pagination and SSE.
ED-04: parser and SQLite tests prove sanitized and bounded excerpts, explicit-source-only extraction and migration/backfill.
FG-01/02: mocked fetch tests verify active game filtering, malformed/oversized responses, cached failures, successful empty responses, expiry, stale suppression and API snapshot.
FG-03: browser tests verify store filtering, expansion, external links and retaining valid offers on failure.

The offer provider is GamerPower, attribution linked in the UI; no promise of perpetual ownership, region or stock availability. The provider does not specify a timezone for its naive dates; expiry uses UTC as documented in spec 004. The displayed ad area has no ad network attached. News excerpts/images require permission review before public deployment. Docker and GitHub Actions execution in the production deployment environment are not verified. The FastAPI test-client deprecation warning remains.

## Navigation, sticky sidebar and dedicated games page (spec 005)

Validation performed on 2026-12-26 using isolated synthetic fixtures (no upstream requests):

| Gate | Result |
| --- | --- |
| Ruff + ESLint | Passed |
| TypeScript | Passed |
| Pytest | 37 passed |
| Vitest | 8 passed |
| Next.js production build | Passed (/jogos-gratis route included) |
| Playwright/Chromium | 11 passed |
| Visual inspection | Desktop 1440px and mobile 390px, production build, no mobile horizontal overflow or browser page errors |

NAV-01/02: browser tests verify thumbnail left/text right in desktop and mobile layouts; ad first; bounded sticky sidebar at two document scroll offsets; short desktop viewport scrolls to the page link; mobile sidebar uses normal flow.
NAV-03/04: zero results and source/search changes preserve global highlights; live SSE event independently updates the banner while a filter excludes the new article; clearing filters is aligned with Resultados and restores unfiltered first page.
NAV-05/06: both entry points navigate to the new page; active navigation, return to home, store/search filtering, external links, network-failure snapshot, expiration, and mobile navigation are tested. Vitest covers combined search/store filters and retaining the selected store when offers disappear.

No backend schema, upstream provider, or dependency changes. Game cards use store-specific styling and icons rather than fabricated cover art. The existing FastAPI test-client deprecation warning remains; the browser runner initially lacked a working Chromium executable and successfully ran after provisioning an isolated temporary Chromium. Docker/production hosting remain unverified.

## Compact sidebar and repository presentation (spec 006)

Validation performed on 2026-12-26:

| Gate | Result |
| --- | --- |
| Ruff + ESLint | Passed |
| TypeScript | Passed |
| Pytest | 37 passed |
| Vitest | 8 passed |
| Next.js production build | Passed |
| Playwright/Chromium | 12 passed |
| Visual inspection | 1440 × 780 production build with synthetic data: 553px sidebar, equal client/scroll height, sticky at 90px, no nested scroll |

SB-01–04: tests cover the three-offer limit, store selection, cached offers on failure, empty state, header link with keyboard activation, ad order, sticky positioning across scroll offsets and short/mobile screen flow. The complete directory remains accessible through the header arrow and main navigation. DOC-01: README describes implemented behavior, setup, stack, architecture, quality gates, specs and deployment prerequisites.

No new dependencies, schema or provider changes. The existing FastAPI test-client deprecation warning remains. Local verification uses synthetic test fixtures; hosted CI and Docker deployment have not been verified.

## Turso cloud profile (spec 007)

Local checks:
- Ruff/ESLint, TypeScript, production Next.js build: passed.
- Pytest: 46 passed (including 9 new cloud/portable migration tests), existing FastAPI test-client dependency warning.
- Vitest: 8 passed.
- Playwright: runner could not start Chromium (system executable target missing and installer blocked by network). Tests did not exercise the application in this environment. Hosted CI remains necessary.
- Remote protocol tests use an isolated SQLite-backed HTTP fixture; no actual Turso credentials or production DB. They verify parameter encoding, transaction/rollback, batching, pagination/search, persistent revision, shared revision cache and feed invalidation, migration, read-only startup, and standalone collector independence.

Production setup (secrets, workflow first run, Render and Vercel smoke checks) is pending authentication and provisioning. Do not claim live deployment until these complete.

## Reviewed production thumbnails (spec 008)

- Ruff/ESLint, TypeScript, production Next.js build: passed.
- Pytest: 51 passed; Vitest: 8 passed. Existing FastAPI test-client deprecation warning.
- IMG-01/02/03: isolated fixtures verify source allowlist, author parsing and third-party credit exclusion, migration and backfill, v3/v4 read-only startup, old-client fallback, and permission enforcement by both the feed and image endpoint.
- Existing progressive thumbnail/cache pipeline remains in place. Browser rendering and the actual production feed/image response require post-deployment verification. Only GameBlast has reviewed publisher terms; third-party image rights are not granted by those terms.

## Legal pages and optional thumbnail publication policy (specs 009–010)

- Ruff/ESLint, TypeScript, production Next.js build: passed. Both legal routes are statically generated.
- Pytest: 53 passed; Vitest: 8 passed. Isolated tests verify reviewed/publisher-feed policy, global switch, licensed credit requirement, blocked and disabled sources, invalid image host, missing license, public author/media credit extraction and v5 backfill.
- Added browser test for legal footer navigation, direct routes, headings, cross-links, privacy contact and 390px layout; local Chromium wrapper was unavailable (missing binary), so hosted CI must validate it.
- Owner confirmed the operator/contact and the publisher-feed publication policy on 2026-12-26. Production deploy and live smoke remain pending merge approval; no new secrets or third-party services were provisioned.

## Simplified navigation and six-game preview (spec 011)

- Local web ESLint, TypeScript, Vitest (8 passed), and production Next.js build: passed. The current local runtime lacks the Python test dependencies and a working Chromium executable; full quality gates run in GitHub Actions.
- PREVIEW-01/02/03: browser coverage updated for the two-link primary navigation, preserved news source controls, six newest preview offers, absence of store selector/header action, retained offers on failure, fewer/expired/empty offers, unavailable state, and keyboard navigation via Ver mais. The dedicated directory keeps its filter/search and full list.
- PREVIEW-04: browser coverage checks ad order, sticky placement when the full column fits, normal flow when it does not, no nested scrollbar or mobile overflow, and reachability of the link below the sixth result.
- No backend, provider, schema or dependency changes.

## Coordinated release versioning (spec 012)

- Local Ruff, ESLint, TypeScript, Pytest (54 passed), Vitest (8 passed) and production build passed. The pre-existing FastAPI test-client deprecation warning remains.
- REL-01/02: the new isolated release-version test verifies all workspace manifests, FastAPI OpenAPI metadata, version-derived User-Agent and release documentation. No schema or dependency changes.
- REL-03: the final PR commit is subject to the full hosted CI, including Playwright, before creating the release tag and merging into main.

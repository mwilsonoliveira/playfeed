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

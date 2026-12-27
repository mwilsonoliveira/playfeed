# Specifications

| ID | Spec | Status |
| --- | --- | --- |
| 001 | [MVP](001-mvp.md) | Implemented; see [verification](../verification.md) |
| 002 | [API and ingestion](002-api.md) | Implemented; see [verification](../verification.md) |
| 003 | [Brazilian sources & highlights](003-br-sources-and-news-highlights.md) | Implemented; see [verification](../verification.md) |
| 004 | [Editorial layout & free games](004-editorial-layout-free-games.md) | Implemented; see [verification](../verification.md) |
| 005 | [Sticky navigation & games page](005-sticky-navigation-and-games-page.md) | Implemented; see [verification](../verification.md) |
| 006 | [Compact sidebar & README](006-compact-sidebar-and-readme.md) | Implemented; see [verification](../verification.md) |
| 007 | [Cloud deployment with Turso](007-turso-cloud-deployment.md) | Implemented locally; cloud validation pending |
| 008 | [Reviewed production thumbnails](008-public-thumbnails.md) | Implemented; deployed and verified |
| 009 | [Legal pages and transparency](009-legal-pages.md) | Implemented locally; publication pending |
| 010 | [Configurable thumbnail publication policy](010-thumbnail-policy.md) | Implemented locally; owner approved publication policy |
| 011 | [Simplified navigation & six-game preview](011-navigation-and-six-game-preview.md) | Implemented; see [verification](../verification.md) |
| 012 | [Monorepo release versioning](012-release-versioning.md) | Implemented; see [verification](../verification.md) |

**Workflow:** discovery → spec & acceptance criteria → design/ADR when needed → tests → implementation → verification. Every requirement has an ID; tests refer to IDs. Specs take precedence over incidental implementation details; update them in the same PR if the agreed behavior changes.

# 012 — Monorepo release versioning

## Scope and acceptance

- **REL-01** The private root workspace, web, API and shared contracts manifests use the same semantic release version. FastAPI's OpenAPI metadata and the collector/image client User-Agent use that same API release version. The `/v1` URL namespace and database schema versions stay independent of product releases.
- **REL-02** Document the release and notable changes in `CHANGELOG.md` and show the current version in the README. Use semantic versioning: increment major for incompatible public contracts, minor for backward-compatible features and patch for fixes. The first coordinated release after 2.0.0 is 2.1.0.
- **REL-03** Run quality gates on the final PR commit; create immutable Git release tag `v<version>` targeting that verified commit before merging it into main (merge commit retains the tagged commit in its ancestry). Never move or overwrite an existing release tag. Verify the published ref and the merged commit/deployment.

## Test plan

An isolated Python test compares all four workspace manifests to the API version and checks the OpenAPI metadata, release identification, changelog, and README. The existing unit, lint, type, build and browser gates remain required. No network or deployment credentials in tests.

## Out of scope

Package publication to public registries, dependency upgrades, database migrations, breaking changes, and new deployment infrastructure.

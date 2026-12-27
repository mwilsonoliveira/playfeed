# Deploy the low-cost Playfeed profile

The frontend is deployed to Vercel with Root Directory `apps/web`, access to workspace files and `pnpm build`. This plan does not promise uninterrupted hosting or unlimited usage. No paid resources are required by these configuration files.

## 1. Turso Cloud

Create a new **libSQL** database named `playfeed` (the established libSQL engine, not the opt-in new Turso Database engine). Keep the database URL and create two database-scoped tokens: a writer for collection/initialization, and a read-only token for Render. Never copy real credentials into source files, logs or chat. If credentials are accidentally exposed, revoke them.

## 2. GitHub Actions — initialize and collect

Under the repository Settings → Secrets and variables → Actions, add repository secrets:

- `TURSO_DATABASE_URL`: the database connection URL (e.g., `libsql://...turso.io`).
- `TURSO_AUTH_TOKEN`: the **writer** token.

Merge the reviewed migration before running the workflow. In Actions → Collect Playfeed → Run workflow, select main. The first run initializes the database using the portable schema and collects both sources. Verify the run succeeds and that the database contains real source metadata. The workflow continues at minutes 7, 22, 37 and 52 UTC; GitHub may delay scheduled jobs. It will not execute production writes on PRs or non-main branches. Rotate secrets separately. Never use the production database for automated tests.

## 3. Render Free

Create the `playfeed-api` web service using the repository `render.yaml` blueprint or manually set Docker runtime, root context `.`, Dockerfile `apps/api/Dockerfile`, branch main, plan Free, health `/health`. The container uses port 8000.

Set environment variables:
- `TURSO_DATABASE_URL`: same URL.
- `TURSO_AUTH_TOKEN`: different database-scoped **read-only** token.
- `PLAYFEED_TURSO_READ_ONLY=true`
- `PLAYFEED_SCHEDULER_ENABLED=false`
- `PLAYFEED_THUMBNAILS_ENABLED=true` and `PLAYFEED_THUMBNAIL_POLICY=publisher-feed` (owner-approved spec 010); use `reviewed` for the prior license-only behavior.
- `PORT=8000`

The service intentionally fails to start if the schema was not initialized first. Never use the full-access writer token on the read API. Verify `/health`, `/v1/feed?limit=1`, `/v1/giveaways` and then SSE. The API can wake from idle slowly; existing loading/error states and periodic retries handle temporary failure. State is durable in Turso, but thumbnail cache on the free Render filesystem is not. Do not add a paid persistent disk or an artificial keep-alive.

## 4. Vercel

Set server-side `API_URL` to the HTTPS Render service origin (no path). Redeploy main and verify the homepage, free games page and a real external link. Do not expose Turso tokens in frontend variables. Review deployment protection/access before making the portal public. Check runtime logs and the collection job status.

## Limits and maintenance

Turso's current free tier has monthly shared read/write/storage quotas. Monitor database usage and optimize indexing/retention if scans grow. The 30s response cache and 15s shared revision check reduce remote reads, but cold starts and instance restarts clear the in-memory cache. Render Free has 750 combined instance hours/month, bandwidth and build limits, and suspends idle services. Review both dashboards before scaling. GitHub scheduled Actions can be delayed or disabled after repository inactivity. Keep backups and monitor last successful source checks. No fabricated news or giveaways are seeded in production.

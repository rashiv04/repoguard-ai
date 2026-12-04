# RepoGuard AI · Professional

A real repository auditing application with a Next.js frontend, FastAPI API, asynchronous Celery worker, PostgreSQL schema, Redis queue, Semgrep, Gitleaks, OSV-Scanner, and configurable OpenAI/Gemini explanations.

**Implementation release, not a verified production deployment.** Real ingestion and all three scanners were exercised in this workspace. Docker, PostgreSQL, Redis job delivery, cloud AI and browser end-to-end execution still require the gates below. No findings or dashboard statistics are fabricated.

## Start locally

Requirements: Docker Engine with Compose v2.20+, Linux amd64, at least 6 GB RAM, outbound HTTPS for image/package downloads, GitHub and OSV advisories. The first build compiles two Go scanners and can take several minutes.

```sh
cp .env.example .env
docker compose up --build
```

Open **http://localhost:3000**, register with a password of at least 12 characters, add a public repository or upload a ZIP, then run an audit. The root `compose.yaml` is canonical. The configuration in `infrastructure/compose.yaml` includes it.

The database initializes before migrations; API and worker wait for migrations and Redis. Only the web port is published, bound to localhost. Local cookie security is deliberately `false` for HTTP; use HTTPS and `COOKIE_SECURE=true` outside local development. Set a unique `POSTGRES_PASSWORD` before first startup. Changing it later does not change an existing PostgreSQL volume password.

**This exact Compose startup has not been executed here because Docker is unavailable.** Build, startup, PostgreSQL and queue gates must pass before you rely on it. Do not expose this release directly to the internet.

## Cloud AI

Set `AI_PROVIDER`, `AI_MODEL`, and `AI_API_KEY` through your server secret manager or local ignored `.env`, then restart the API. Supported providers are `openai` and `gemini`. The worker and frontend do not receive the key. No key is required to ingest or scan a repository.

AI receives existing finding metadata and sanitized excerpts, with source string literals and comments withheld. Gitleaks evidence is never sent. Structured responses are validated by Pydantic. A missing key or invalid provider response returns a visible 503, not a fabricated explanation.

Patches are optional. Structure is checked in the API, then the worker retrieves the original commit and applies the patch to a disposable single-file copy. Python syntax and JSON parsing checks are supported. Repository tests and formatters are not executed. Sanitization often means that a proposed patch cannot apply; validation reports that failure. Human review is always required.

## What is implemented

- Session-cookie authentication, Argon2 passwords, ownership checks, origin validation, Redis rate limiting, audit records.
- Public GitHub clone (shallow or full), commit and branch metadata, bounded ZIP extraction, file/language/manifest inventory, explicit exclusions.
- Real scanner adapters with versions, timings, failures, coverage and normalized stable fingerprints. Four bundled Semgrep rules provide a **limited baseline**, not comprehensive SAST coverage.
- Persisted repositories, scans, tool runs, findings, events, AI analyses and patches with UUID IDs and an explicit Alembic migration.
- Live scan events (SSE), filtered/paginated findings, dashboard charts, scan history, conservative comparisons, PDF/JSON reports.
- Responsive charcoal/navy/emerald UI, loading/error/empty states, Monaco evidence and diff viewers, keyboard focus styles and reduced-motion support.
- Docker definitions, CI gates, intentionally vulnerable fixtures, tests, API contracts, architecture and security documentation.

Detailed status: [docs/status.md](docs/status.md). Actual test evidence: [docs/verification.md](docs/verification.md).

## Tests

Python 3.12 and Node 24:

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r apps/api/requirements.lock
pytest -m 'not real'
cd apps/web
npm ci
npm test
npm run build
```

Run actual scanners and network tests inside the built worker:

```sh
docker compose exec worker pytest -m real /tests
docker compose exec -e RG_TEST_POSTGRES=1 worker pytest /tests/integration/test_postgres.py
cd apps/web
npx playwright install --with-deps chromium
npm run test:e2e
```

`tests/fixtures/vulnerable.zip` deliberately contains unsafe `eval`, a nonfunctional synthetic credential, and Django 2.2.0. Never execute fixture source. Real tests call real engines; parser unit tests use small synthetic JSON solely to verify normalization.

Unit API tests use an isolated SQLite database and stub queue dispatch/rate limiting. They do **not** prove PostgreSQL or Redis operation. The real ZIP-worker integration test invokes the actual worker function and scanners, using SQLite persistence; this does **not** prove broker delivery.

## Limits and coverage

Defaults: 50 MiB compressed upload, 512 MiB checkout/archive expansion, 50,000 files, 1 MiB per eligible source file, 300 seconds per subprocess, 32 MiB captured process output, one concurrent scan per worker. Limits are environment-configurable through `Settings` (Compose overrides require adding the corresponding variables). Per-process directory-size polling bounds normal growth but is not an atomic disk quota; use a bounded volume in deployment.

Git hooks, LFS smudging and submodule initialization are disabled. Binary, generated, vendored and oversized files are excluded from the working-tree snapshot. Full-history Gitleaks can inspect history beyond snapshot exclusions. Scanner internal filters and unsupported dependency formats can further reduce coverage. `files_scanned` is Semgrep's measured count, not a cross-tool union; unavailable counts remain unknown.

Comparison fingerprints use tool, rule, path and line. Moved code may appear new. Absence is reported as `not_observed`, never automatically resolved without a proof of comparable coverage. AI analyses are cached per finding/provider/model. Commit-based scan caching and cross-file patch validation are not implemented.

ZIP originals are retained to support rescans. Normal scan/patch checkouts are automatically removed. Hard-killed workers can leave directories; run the cleanup script **with workers stopped**. Account deletion, upload retention UI and distributed storage quotas remain follow-up work.

## Development and continuation

See [docs/deployment.md](docs/deployment.md) for configuration, service commands and rollout gates; [docs/next-steps.md](docs/next-steps.md) gives the next executable work. Source is packaged without `.env`, installed dependencies or generated caches. No GitHub remote was connected, so no pull request or deployment was created.

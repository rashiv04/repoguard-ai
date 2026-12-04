# Actual verification results

Executed on 2026-10-08 in the supplied workspace.

| Check | Result |
|---|---|
| Python suite, including real scanner/network tests | **36 passed, 1 skipped**, one Starlette/httpx deprecation warning |
| Skipped Python test | Real PostgreSQL round trip: no PostgreSQL server available |
| Real public clone | Passed; octocat/Hello-World HEAD resolved to `7fd1a60b01f91b314f59955a4e4d4e80d8edf11d` during verification |
| Semgrep | 1.180.0; real unsafe-eval finding detected |
| Gitleaks | 8.24.2; nonfunctional synthetic fixture credential detected; evidence redacted |
| OSV-Scanner | 2.0.2; actual advisory-backed findings for Django 2.2.0 |
| Real ingestion → worker → scanner → persistence → API → PDF | Passed using a ZIP fixture and SQLite; direct worker invocation, not broker delivery |
| Authentication / cross-user resource access | Passed in API integration tests |
| Archive traversal, links, bombs and body limits | Passed |
| Clone-process timeout / worker failure cleanup | Passed |
| Isolated patch application / Python syntax rejection | Passed; original file unchanged |
| Conservative comparison | Passed; missing finding in a partial scan was not called resolved |
| Alembic upgrade → downgrade → upgrade | Passed on SQLite; not PostgreSQL |
| PostgreSQL DDL compilation | Passed, including native UUID columns |
| Frontend component suite | **2 passed** (Vitest / React Testing Library) |
| Next.js production build / TypeScript | Passed; all page routes compiled |
| Live HTTP smoke | Production landing HTML, FastAPI liveness and Next.js API proxy passed |
| Playwright discovery | Two E2E tests listed successfully |
| Browser E2E | **Not run**: Chromium download returned an invalid/truncated archive; database/queue stack unavailable |
| Compose | YAML and static no-privileged/key-isolation checks passed; `docker compose` could not execute |
| Cloud AI | **Not run**: no provider credentials supplied |
| GitHub write/PR/deployment | **Not run**: no connected remote or deployment |

Evidence logs are in `docs/verification/`. Scanners were downloaded/installed for these tests rather than replaced with mocks. Network proxy allowlisting and explicit Semgrep project-root handling were corrected after the first real-test failures. Final executed tests passed after those fixes.

The API test harness stubs Redis rate checks and Celery publication while using real SQLAlchemy persistence. The real ZIP integration calls the actual worker function and binaries. These tests cannot be cited as evidence of PostgreSQL locking/UUID behavior, Redis/Celery delivery, Docker resource enforcement, cloud AI quality, visual correctness or production security.

The PDF test validates generation and content type/signature; it does not establish typography/layout quality. The frontend was compiled and served, but not visually reviewed in a browser. JSON parser unit data are synthetic normalization inputs, never displayed as application findings.

# Next executable work

1. On a Docker-capable Linux amd64 host, run `cp .env.example .env` and `docker compose up --build`. Fix any build/start issues before proceeding. The current environment could not execute Docker.
2. Run the worker real tests, PostgreSQL integration test and Playwright workflow documented in README. Inspect persisted findings and coverage in the browser. Add an explicit Redis/Celery broker-delivery assertion and failed-worker reconciliation tests.
3. Configure a supported OpenAI/Gemini key using the API service secret mechanism; exercise explanations, rejected provider output, patch generation and queued copy validation. No live AI call has been made yet.
4. Add precise per-rule/per-file coverage before implementing proven resolved findings; current `not_observed` behavior is deliberately conservative.
5. Improve stable fingerprint relocation, vetted broad SAST rules, unsupported OSV manifest reporting, protected commit cache, upload object storage and per-user disk quotas.
6. Add job leases, transactional outbox, resumable queue publication, retention/deletion jobs, single-job sandbox boundaries, enforced egress, least-privilege DB roles and authenticated Redis.
7. Add optional isolated test execution only after a dedicated no-credentials sandbox exists. Do not enable repository tests in the API/worker process.
8. Add GitHub App authentication for private repositories only after an app is connected. No personal access token form should be added.
9. Connect a writable GitHub remote, push the local feature branch, and open a review PR. Do not merge or deploy without user approval.

Project code, pinned dependency locks, tests, source contracts and verification evidence are included. No hidden state is required to continue.

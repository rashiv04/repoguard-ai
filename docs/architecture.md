# Architecture

The browser uses Next.js App Router with TanStack Query for server state, Framer Motion for small entry transitions, Recharts for persisted metrics, and Monaco for read-only evidence/diff inspection. Same-origin Next.js rewrites proxy `/api/*` to FastAPI. The session token is an HttpOnly cookie; the server stores only its SHA-256 digest. Database records are always resolved through resource ownership checks.

FastAPI validates requests and persists a queued scan before handing its UUID to Celery over Redis. An isolated non-root worker atomically claims that queued record, clones or extracts source, inventories it, and creates an eligible-file snapshot. Gitleaks runs first; Semgrep evidence overlapping known secret locations is withheld. Each engine produces an independent tool-run record. Errors become failed/partial scan statuses; they never become a clean result.

PostgreSQL stores users, login_sessions, repositories, scans, scan_tool_runs, file_inventory, findings, ai_analyses, fix_suggestions, scan_events and audit_logs. Explicit UUID fields, foreign keys, timestamps, uniqueness constraints and indexes are frozen in Alembic revision 0001. API reads use SQLAlchemy queries. Findings have deterministic SHA-256 fingerprints based on scanner/rule/path/line.

SSE reads persisted events and terminates after a terminal scan state. The UI additionally polls scan and findings data so network reconnects do not determine correctness. Reports query the same records as the dashboard. Dashboard metrics count all scans, including recurring occurrences, and label this scope.

AI calls happen only in the API service. The provider abstraction supports OpenAI chat completions and Gemini generateContent, validates output with Pydantic, and caches explanations. It does not autonomously discover or promote vulnerabilities. Fix requests enqueue a separate worker task without disclosing the AI key to scanners.

Worker temporary directories are context-managed. Patch validation re-fetches the original commit, applies a constrained text diff to a disposable single-file copy, then uses Python AST or JSON parsing where supported. No repository package installation, test runner, script, shell command from repository content, hook, formatter configuration or LFS client is executed.

## Module map

- `apps/api/repoguard/config.py`, `db.py`, `models.py`: configuration and persistence.
- `auth.py`, `body_limit.py`, `safety.py`: authentication and input/process boundaries.
- `ingestion.py`, `scanners.py`, `tasks.py`: retrieval, actual engines and background orchestration.
- `ai.py`, `patches.py`, `reports.py`: structured AI, disposable patch validation and report rendering.
- `main.py`: API route wiring, ownership resolution, stream/report/query endpoints.
- `apps/web/app`: pages; `components`: shared shell, API client and reusable states.
- `apps/worker`: worker responsibility documentation; worker executes shared Python modules.
- `packages/contracts/openapi.json`: generated REST contract from the actual FastAPI application.
- `infrastructure`: Docker build definitions, Compose include, cleanup script.

## Scale and consistency limits

Worker concurrency is one; additional container replicas can process independent jobs. Scan claim uses a conditional SQL update; duplicate deliveries do not re-run claimed scans. PostgreSQL row locking serializes scan creation for one repository. Redis is configured without eviction. Broker delivery is not an outbox transaction: queue publication errors mark scans failed, and a worker crash can leave a scan active. Implement a lease/reaper and transactional outbox before reliable multi-tenant deployment.

No shared commit cache, incremental scanning, distributed quota service, horizontal SSE event bus or object-storage lifecycle exists yet. Inventory rows and findings for large scans are materialized in memory; quotas bound input but very large dependency finding sets still require additional pagination/streaming work.

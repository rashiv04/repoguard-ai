# Local deployment and verification gates

## Services

| Service | Purpose | Privilege / persistence |
|---|---|---|
| web | Next.js standalone server, API proxy | node user, read-only root, localhost:3000 |
| api | FastAPI, reports, AI | UID 10001, read-only root, source volume |
| worker | Celery, Git and real scanner binaries | UID 10001, read-only root, limited CPU/RAM/PIDs |
| migrate | Alembic init/upgrade | one-shot, waits for database |
| db | PostgreSQL 17 | internal port, persistent database volume |
| redis | Redis 7.4 queue | internal port, AOF, no eviction |

No Docker socket is mounted. No service uses `privileged`. The web build embeds `http://api:8000` as its internal proxy target. Local `npm run dev` defaults to localhost:8000.

## Operations

```sh
docker compose config -q
docker compose up --build
docker compose ps
docker compose logs --tail=100 api worker
docker compose exec api alembic current
```

A repository upload is validated before persistence. Original ZIPs stay in `/data/uploads`; temporary checkouts use `scan-*` and `fix-*`. To clean abandoned work, stop workers and run `infrastructure/scripts/cleanup.py --workspace /data --workers-stopped`. Mount the script or invoke its contents in the appropriate worker container; do not point it at active work.

`docker compose down` retains volumes. `docker compose down -v` **deletes stored audits and uploads**; use only for disposable test instances.

## Required gates before release

1. Build the images and execute Compose startup on an actual Docker host.
2. Run PostgreSQL migration up/down in a disposable database; run the PostgreSQL integration test.
3. Run a real queued ZIP scan and a public GitHub scan through the browser; verify durable records after restart.
4. Run Playwright; inspect desktop/mobile layouts and Monaco loading. Its default loader currently requires CDN access.
5. Supply an AI key securely; run both explanations and patch validation against supported model versions. Never add the key to Git.
6. Test worker termination/recovery and SIGKILL cleanup; implement queue lease/outbox reconciliation.
7. Enforce egress/DNS policy, job isolation, database least privilege, aggregate upload quotas and retention.
8. Enable HTTPS, secure cookies, restricted hosts, shared user-based throttling and trusted proxy configuration.
9. Pin container image digests; refresh scanner versions, add supply-chain scanning, backups and restore drills.
10. Review provider data disclosure, baseline SAST rule coverage and user-facing limitations.

Readiness checks currently verify database/Redis availability, not live worker consumption or scanner health. CI provides additional gates, but has not been run on GitHub. Do not treat these definitions as deployment verification.

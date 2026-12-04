# API

Base: `/api/v1`. Interactive schema: `/docs`; exported schema: `packages/contracts/openapi.json`. Authentication uses the `rg_session` HttpOnly cookie. Browser POST requests with a session require `Origin` to equal `FRONTEND_ORIGIN`.

| Method | Path | Behavior |
|---|---|---|
| POST | `/auth/register` | `{email,password}`; minimum 12-character password; 201 + cookie |
| POST | `/auth/login` | Credentials; issues revocable session |
| POST | `/auth/logout` | Revokes current session |
| GET | `/auth/me` | Current user ID/email |
| POST | `/repositories` | `{url}`; normalized public GitHub URL; 201 |
| POST | `/repositories/upload` | Multipart `file`; validated ZIP; 201 |
| GET | `/repositories` | Owned repositories, up to 500 |
| GET | `/repositories/{id}` | Metadata + scan history |
| GET | `/repositories/{id}/files` | `scan_id`, `offset`, `limit` (max 500) |
| POST | `/repositories/{id}/scans` | `{full_history:false}`; 202; rejects concurrent active scan |
| GET | `/scans/{id}` | Scan + engine statuses/versions/timing/coverage |
| GET | `/scans/{id}/events` | SSE persisted events; `done` event at terminal state |
| GET | `/scans/{id}/findings` | `severity`, `scanner`, `q`, `path`, `offset`, `limit`; `{total,items}` |
| GET | `/scans/{id}/compare/{other_id}` | Old → later scan; same repository only |
| GET | `/findings/{id}` | Evidence, analyses and patch validation records |
| POST | `/findings/{id}/explain` | Cached structured AI explanation; 503 when unavailable |
| POST | `/findings/{id}/suggest-fix` | Generates/reuses AI proposal; structure checks; queues copy validation |
| GET | `/scans/{id}/report` | `format=json` or `pdf`; attachment |
| GET | `/dashboard` | Aggregate persisted metrics and latest scans |
| GET | `/settings` | Nonsecret provider configuration and limits |
| GET | `/health/live` | Process liveness; also exposed without API prefix |
| GET | `/health/ready` | PostgreSQL + Redis connectivity; 503 if unavailable |

`queued → ingesting → scanning → completed / partial / failed`. Completed means all engines returned usable results, not that all code is covered or secure. See each engine's coverage and exclusions. Gitleaks and OSV file counts remain unknown. Scanner failures are recorded individually.

Unauthorized resources return 404; unauthenticated requests return 401. Rate-limit backend failure fails closed with 503. Oversized bodies return 413; malformed/unsafe archives return 422. AI errors return generic messages that do not leak keys or provider payloads.

Comparison returns `new`, `recurring`, `not_observed`, `resolved` (currently always empty), severity changes and explicit limitations. No missing finding is automatically called resolved.

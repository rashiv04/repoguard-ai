# Threat model and deployment boundary

## Assets and trust boundaries

Assets: credentials, session tokens, AI API keys, source confidentiality, finding integrity, other users' records and host availability. Attackers can control repository content, GitHub URLs, uploaded archives, source comments, scanner configuration files, and AI-triggering evidence. Scanners, parsers, advisory servers and cloud providers are external dependencies.

| Threat | Implemented control | Remaining limitation |
|---|---|---|
| SSRF and command injection | Exact HTTPS github.com URL grammar; no userinfo/ports/query; Git redirect denial; argument-vector subprocesses; no shell | Network-layer egress allowlisting/DNS enforcement is not deployed; trusted operator proxy settings may be inherited |
| ZIP traversal/symlinks/bombs | Reject absolute/parent/backslash/drive/.git paths, symlinks, duplicates, extreme expansion; streamed request and extraction limits | No filesystem/project disk quota; ZIP originals need lifecycle quotas |
| Host execution | No repository scripts, hooks, submodules, LFS, package installs or custom formatters/tests | Scanner/parser vulnerabilities remain possible |
| Scanner configuration evasion | Operator-owned Gitleaks/OSV config; working snapshot strips repository scanner configs; Semgrep uses bundled rules | Semgrep internal defaults may exclude files; narrow baseline rule coverage |
| Resource exhaustion | Subprocess timeout/output limits; process-group kill; file/size limits; worker CPU/memory/PID limits in Compose | Container enforcement unverified; directory polling is not atomic; dependency finding explosions need additional caps |
| Secret disclosure | Redacted Gitleaks reports; secret evidence withheld; source literals/comments sanitized; known secret-line overlap withheld; no raw scanner logs in DB | Heuristic sanitization is not a formal DLP guarantee; perform a provider-data review before confidential use |
| Cross-user access | Per-resource ownership checks; Argon2; opaque revocable session cookies; origin check; SameSite Strict | No email verification, MFA, account recovery or session-management UI |
| Prompt injection | Source treated as data; fixed instruction; validated response schema; no AI tools or autonomous actions | AI advice and patches can still be incorrect; mandatory human review |
| Malicious patches | Path/header validation; no file modes/renames/binary patches; disposable copy; exact-commit checkout; syntax-only checks | Single-file validation only; arbitrary tests intentionally disabled; patch does not establish functional/security correctness |
| Supply chain | Exact Python/npm locks; pinned scanner release versions and build paths | Container base image digests not pinned; locks lack hashes; no SBOM/signature gate; scanner versions need maintenance |
| Container escape | Non-root API/worker/web; dropped capabilities; no-new-privileges; read-only roots; no Docker socket or privileged container | Ordinary containers are not hostile-code sandboxes; worker has DB/Redis access and broad network reach |

## Do not deploy as a public multi-tenant service yet

Compose is a local orchestration baseline. It has **not** been executed here. The database and Redis are internal but not independently authenticated/role-isolated from all application services. The worker shares a source volume and persistence credentials. A compromised scanner could reach other data through these credentials. Strong scan-per-job sandboxing (gVisor/microVM), authenticated broker transport, narrowly scoped job/result channels and enforced egress controls are required before hostile multi-tenant operation.

Rate limiting keys on the directly connected client address and path. Behind Next.js, addresses may collapse to one proxy, and dynamic resource paths can split limits. Replace this with trusted-proxy handling and authenticated-user/global quotas before public use. Cookie sessions expire but expired-row cleanup and active SSE reauthentication remain work items.

Cloud providers receive sanitized excerpts, not complete repositories. Regex-based generic sanitization can miss unusual literals or encodings; do not claim zero disclosure risk for confidential repositories. Private GitHub App ingestion is not implemented.

Normal temporary work is cleaned on success and exception; SIGKILL/OOM may bypass cleanup. A stopped-worker cleanup command is provided. It deliberately avoids deleting retained ZIP originals. Global upload retention, privacy deletion and disk accounting need implementation.

Audit logging currently records repository creation, scan requests and AI requests; it is not a tamper-evident compliance audit trail. Logs should remain access-controlled. Do not log provider responses, archive bytes, raw source or environment values.

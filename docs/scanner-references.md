# Integration references

CLI options were inspected on the actual installed binaries and exercised against fixtures.

- Gitleaks: https://github.com/gitleaks/gitleaks — `dir` / `git`, JSON report path, `--redact=100`, trusted config and ignore path.
- OSV: https://google.github.io/osv-scanner/output/ and https://github.com/google/osv-scanner/blob/main/docs/scan-source.md — v2 `scan source`, recursive scan, JSON output.
- Semgrep: https://semgrep.dev/docs/category/local-and-cli-scans — `scan`, local rule configuration, JSON output, disabled metrics/version check and explicit project root.

Pinned versions are listed in verification.md; future upgrades must rerun CLI tests and fixture assertions. Latest release documentation may describe options unavailable in an older pinned binary, so the executed binary help and tests remain the compatibility gate.

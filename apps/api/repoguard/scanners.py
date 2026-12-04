import hashlib, json, time
from pathlib import Path
from .safety import run, redact

RULES = Path(__file__).with_name("rules.yaml")


def normalize(
    tool, rule, title, path, line=None, severity="unknown", evidence="", details=None
):
    # Rule + relative location stays stable across commits; no secret enters fingerprint.
    fingerprint = hashlib.sha256(
        f"{tool}|{rule}|{path}|{line or 0}".encode()
    ).hexdigest()
    return dict(
        scanner=tool,
        rule_id=rule,
        title=redact(title),
        path=path,
        line=line,
        severity=severity,
        evidence=redact(evidence),
        details=details or {},
        fingerprint=fingerprint,
    )


def relative(path, root):
    p = Path(path)
    if p.is_absolute():
        try:
            return str(p.relative_to(root))
        except ValueError:
            return "[external path omitted]"
    return str(p).removeprefix("./")


def parse(tool, data, root):
    result = []
    if tool == "semgrep":
        for r in data.get("results", []):
            e = r["extra"]
            severity = {"ERROR": "high", "WARNING": "medium", "INFO": "low"}.get(
                e.get("severity"), "unknown"
            )
            result.append(
                normalize(
                    tool,
                    r["check_id"],
                    e.get("message", "Static analysis finding"),
                    relative(r["path"], root),
                    r["start"]["line"],
                    severity,
                )
            )
    elif tool == "gitleaks":
        for r in data:
            result.append(
                normalize(
                    tool,
                    r["RuleID"],
                    r.get("Description", "Exposed credential"),
                    relative(r["File"], root),
                    r.get("StartLine"),
                    "high",
                    "[Secret evidence withheld]",
                    {"commit": r.get("Commit"), "history": bool(r.get("Commit"))},
                )
            )
    else:
        for group in data.get("results", []):
            path = relative(group.get("source", {}).get("path", ""), root)
            for package in group.get("packages", []):
                pkg = package.get("package", {})
                for v in package.get("vulnerabilities", []):
                    fixed = sorted(
                        {
                            e["fixed"]
                            for a in v.get("affected", [])
                            for ran in a.get("ranges", [])
                            for e in ran.get("events", [])
                            if "fixed" in e
                        }
                    )
                    sev = (
                        v.get("database_specific", {})
                        .get("severity", "unknown")
                        .lower()
                    )
                    if sev not in ["critical", "high", "medium", "low"]:
                        sev = "unknown"
                    result.append(
                        normalize(
                            tool,
                            v["id"],
                            v.get("summary", v["id"]),
                            path,
                            severity=sev,
                            details={
                                "package": pkg.get("name"),
                                "version": pkg.get("version"),
                                "ecosystem": pkg.get("ecosystem"),
                                "fixed_versions": fixed,
                                "aliases": v.get("aliases", []),
                            },
                        )
                    )
    return list({r["fingerprint"]: r for r in result}.values())


def execute(tool, root, history, output):
    start = time.monotonic()
    version = None
    try:
        rc, v, _ = run(
            [tool, "version" if tool == "gitleaks" else "--version"], timeout=15
        )
        if rc:
            raise ValueError("Cannot determine scanner version")
        version = redact(v.strip())[:200]
        if tool == "semgrep":
            args = [
                tool,
                "scan",
                "--config",
                str(RULES),
                "--json",
                "--metrics=off",
                "--disable-version-check",
                "--no-git-ignore",
                "--semgrepignore-v2",
                "--project-root",
                str(root),
                "--max-target-bytes",
                "1048576",
                str(root),
            ]
        elif tool == "gitleaks":
            args = [
                tool,
                "git" if history else "dir",
                str(root),
                "--redact=100",
                "--report-format",
                "json",
                "--report-path",
                str(output),
                "--exit-code",
                "1",
                "--ignore-gitleaks-allow",
                "--config",
                str(RULES.with_name("gitleaks.toml")),
                "--gitleaks-ignore-path",
                str(RULES.with_name("empty.ignore")),
            ]
        else:
            args = [
                tool,
                "scan",
                "source",
                "--recursive",
                "--no-ignore",
                "--config",
                str(RULES.with_name("osv.toml")),
                "--format",
                "json",
                str(root),
            ]
        code, out, _ = run(args, cwd=root)
        # osv-scanner exits 128 when no supported manifests or lockfiles exist.
        no_packages = tool == "osv-scanner" and code == 128
        if code not in (0, 1) and not no_packages:
            raise ValueError(f"Scanner exited with status {code}")
        data = (
            {"results": []}
            if no_packages
            else json.loads(output.read_text() if tool == "gitleaks" else out)
        )
        coverage = {
            "history": history if tool == "gitleaks" else False,
            "files_scanned": None,
            "scope": "eligible source snapshot",
            "limitations": [],
        }
        status = "completed"
        if tool == "semgrep":
            coverage["files_scanned"] = len(data.get("paths", {}).get("scanned", []))
            coverage["limitations"] = [
                "Bundled limited baseline rules; not comprehensive SAST; scanner internal default exclusions may apply"
            ]
            coverage["skipped"] = data.get("paths", {}).get("skipped", [])
            coverage["rule_count"] = (
                len(data.get("rules", [])) if "rules" in data else None
            )
            if data.get("errors"):
                status = "partial"
                coverage["errors"] = len(data["errors"])
        if tool == "osv-scanner":
            coverage["limitations"] = [
                "Advisory network required; unsupported manifests are not covered; severity may be unknown"
            ]
            if no_packages:
                coverage["limitations"].insert(
                    0, "No supported dependency manifests or lockfiles found"
                )
        return dict(
            tool=tool,
            status=status,
            version=version,
            duration_ms=int((time.monotonic() - start) * 1000),
            coverage=coverage,
        ), parse(tool, data, root)
    except Exception as e:
        return dict(
            tool=tool,
            status="failed",
            version=version,
            duration_ms=int((time.monotonic() - start) * 1000),
            coverage={},
            error=redact(type(e).__name__ + ": " + str(e))[:400],
        ), []

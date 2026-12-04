import shutil, tempfile
from pathlib import Path
from celery import Celery
from sqlalchemy import select, update
from .config import settings
from .db import Session
from .models import Scan, Repository, ToolRun, File, Finding, Event, now
from .ingestion import ingest, inventory
from .scanners import execute
from .safety import sanitize_code

celery = Celery("repoguard", broker=settings.redis_url, backend=settings.redis_url)
celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=1500,
    task_time_limit=1560,
    task_acks_late=False,
)


def event(db, scan, message):
    db.add(Event(scan_id=scan.id, message=message))
    db.commit()


@celery.task(name="repoguard.scan")
def scan_repository(scan_id):
    Path(settings.workspace).mkdir(parents=True, exist_ok=True)
    with Session() as db:
        claim = db.execute(
            update(Scan)
            .where(Scan.id == scan_id, Scan.status == "queued")
            .values(status="ingesting")
        )
        db.commit()
        if not claim.rowcount:
            return
        scan = db.get(Scan, scan_id)
        repo = db.get(Repository, scan.repository_id)
        try:
            with tempfile.TemporaryDirectory(
                prefix="scan-", dir=settings.workspace
            ) as temp:
                root = Path(temp) / "repository"
                event(
                    db,
                    scan,
                    "Retrieving repository; hooks, submodules and LFS disabled",
                )
                ingest(repo, scan, root)
                rows = inventory(root)
                scan.file_count = len(rows)
                scan.exclusions = (
                    scan.exclusions
                    + ["Submodule content not fetched", "Git LFS content not fetched"]
                    + [r["path"] + ": " + r["excluded"] for r in rows if r["excluded"]]
                )
                for r in rows:
                    db.add(File(scan_id=scan.id, **r))
                scan.status = "scanning"
                db.commit()
                # Scan eligible files in a separate snapshot. Never follow repository symlinks.
                snapshot = Path(temp) / "snapshot"
                snapshot.mkdir()
                for r in rows:
                    if not r["excluded"]:
                        target = snapshot / r["path"]
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(root / r["path"], target)
                # Repository-supplied scanner configuration is not trusted.
                for p in snapshot.rglob("*"):
                    if p.name in (
                        ".gitleaks.toml",
                        ".gitleaksignore",
                        ".semgrepignore",
                        "osv-scanner.toml",
                    ):
                        p.unlink(missing_ok=True)
                statuses = []
                secret_locations = set()
                for tool in ("gitleaks", "semgrep", "osv-scanner"):
                    event(db, scan, "Running " + tool)
                    target = (
                        root
                        if tool == "gitleaks" and scan.full_history and repo.url
                        else snapshot
                    )
                    meta, findings = execute(
                        tool,
                        target,
                        bool(scan.full_history and repo.url),
                        Path(temp) / (tool + ".json"),
                    )
                    statuses.append(meta["status"])
                    db.add(ToolRun(scan_id=scan.id, **meta))
                    if tool == "semgrep":
                        scan.files_scanned = meta["coverage"].get("files_scanned")
                    for f in findings:
                        if tool == "gitleaks":
                            secret_locations.add((f["path"], f["line"]))
                        if tool == "semgrep":
                            p = snapshot / f["path"]
                            if (
                                p.is_file()
                                and p.is_relative_to(snapshot)
                                and not p.is_symlink()
                            ):
                                lines = p.read_text(errors="replace").splitlines()
                                i = f["line"] or 1
                                f["evidence"] = (
                                    "[Evidence withheld: secret detected nearby]"
                                    if any(
                                        path == f["path"]
                                        and line
                                        and i - 3 <= line <= i + 3
                                        for path, line in secret_locations
                                    )
                                    else sanitize_code(
                                        "\n".join(lines[max(0, i - 4) : i + 3])
                                    )
                                )
                        db.add(Finding(scan_id=scan.id, **f))
                    db.commit()
                scan.status = (
                    "completed"
                    if all(x == "completed" for x in statuses)
                    else (
                        "failed" if all(x == "failed" for x in statuses) else "partial"
                    )
                )
        except Exception as exc:
            db.rollback()
            scan = db.get(Scan, scan_id)
            scan.status = "failed"
            scan.error = (
                type(exc).__name__
                + ": ingestion or processing failed; check limits and connectivity"
            )
        finally:
            scan.finished_at = now()
            event(db, scan, "Scan " + scan.status + "; temporary checkout removed")


@celery.task(name="repoguard.validate_fix")
def validate_fix(fix_id):
    from .models import Fix
    from .patches import check_in_copy
    from .safety import run
    from types import SimpleNamespace

    with Session() as db:
        fix = db.get(Fix, fix_id)
        if not fix:
            return
        finding = db.get(Finding, fix.finding_id)
        scan = db.get(Scan, finding.scan_id)
        repo = db.get(Repository, scan.repository_id)
        try:
            with tempfile.TemporaryDirectory(
                prefix="fix-", dir=settings.workspace
            ) as tmp:
                root = Path(tmp) / "repository"
                target = SimpleNamespace(full_history=True, exclusions=[])
                ingest(repo, target, root)
                if repo.url:
                    if not scan.commit_sha:
                        raise ValueError("Original commit unavailable")
                    code, _, _ = run(
                        [
                            "git",
                            "-c",
                            "core.hooksPath=/dev/null",
                            "checkout",
                            "--detach",
                            scan.commit_sha,
                        ],
                        cwd=root,
                    )
                    if code:
                        raise ValueError("Original commit unavailable")
                fix.validation = check_in_copy(fix.patch, finding.path, root)
        except Exception:
            fix.validation = {
                "structure": "valid",
                "application": "failed",
                "tests": "not_run",
                "reason": "Exact source retrieval or isolated patch validation failed",
            }
        db.commit()

import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("COOKIE_SECURE", "false")
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker
import pytest
from repoguard import main
from repoguard.db import Base, session
from repoguard.models import Scan, Finding, Repository


@pytest.fixture
def client(monkeypatch, tmp_path):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine, expire_on_commit=False)

    def override():
        with sessions() as db:
            yield db

    main.app.dependency_overrides[session] = override
    monkeypatch.setattr(main.redis, "eval", lambda *a: 1)
    monkeypatch.setattr(main.settings, "workspace", str(tmp_path))
    monkeypatch.setattr(main.scan_repository, "delay", lambda *a: None)
    c = TestClient(main.app, headers={"origin": "http://localhost:3000"})
    yield c, sessions
    main.app.dependency_overrides.clear()
    engine.dispose()


def register(c, email="one@example.com"):
    r = c.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "long-test-password-123"},
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_auth_ownership_reports_compare(client):
    c, sessions = client
    register(c)
    repo = c.post(
        "/api/v1/repositories", json={"url": "https://github.com/octocat/Hello-World"}
    ).json()
    r = c.post(f"/api/v1/repositories/{repo['id']}/scans", json={})
    assert r.status_code == 202
    sid = r.json()["id"]
    with sessions() as db:
        s = db.get(Scan, sid)
        s.status = "completed"
        s.commit_sha = "a" * 40
        db.add(
            Finding(
                scan_id=sid,
                fingerprint="f" * 64,
                scanner="semgrep",
                rule_id="eval",
                severity="high",
                title="Unsafe eval",
                path="app.py",
                line=1,
                evidence="eval(user_input)",
            )
        )
        newer = Scan(repository_id=repo["id"], status="partial")
        db.add(newer)
        db.commit()
        newid = newer.id
    assert c.get(f"/api/v1/scans/{sid}/findings").json()["total"] == 1
    pdf = c.get(f"/api/v1/scans/{sid}/report?format=pdf")
    assert pdf.content.startswith(b"%PDF")
    report = c.get(f"/api/v1/scans/{sid}/report").json()
    assert report["severity_summary"]["high"] == 1
    comparison = c.get(f"/api/v1/scans/{sid}/compare/{newid}").json()
    assert comparison["resolved"] == []
    assert len(comparison["not_observed"]) == 1
    c.post("/api/v1/auth/logout")
    assert c.get("/api/v1/auth/me").status_code == 401
    register(c, "two@example.com")
    assert c.get(f"/api/v1/scans/{sid}").status_code == 404
    assert c.get(f"/api/v1/repositories/{repo['id']}").status_code == 404
    assert c.get("/api/v1/repositories").json() == []


def test_csrf(client):
    c, _ = client
    register(c)
    r = c.post(
        "/api/v1/repositories",
        json={"url": "https://github.com/a/b"},
        headers={"origin": "https://evil.example"},
    )
    assert r.status_code == 403


def test_ai_unconfigured(client):
    c, _ = client
    register(c)
    assert c.get("/api/v1/settings").json()["ai_configured"] is False


def test_worker_failure_cleans_checkout(client, monkeypatch, tmp_path):
    from repoguard import tasks

    c, sessions = client
    register(c)
    repo = c.post(
        "/api/v1/repositories", json={"url": "https://github.com/octocat/Hello-World"}
    ).json()
    sid = c.post(f"/api/v1/repositories/{repo['id']}/scans", json={}).json()["id"]
    monkeypatch.setattr(tasks, "Session", sessions)

    def broken(repo, scan, root):
        root.mkdir()
        (root / "file").write_text("partial checkout")
        raise TimeoutError()

    monkeypatch.setattr(tasks, "ingest", broken)
    tasks.scan_repository(sid)
    with sessions() as db:
        assert db.get(Scan, sid).status == "failed"
    assert not list(tmp_path.glob("scan-*"))


@pytest.mark.real
def test_real_zip_worker_to_report(client, monkeypatch, tmp_path):
    import io, zipfile
    from pathlib import Path
    from repoguard import tasks

    c, sessions = client
    register(c)
    archive = io.BytesIO()
    source = Path(__file__).parents[1] / "fixtures" / "vulnerable"
    with zipfile.ZipFile(archive, "w") as z:
        for file in source.iterdir():
            if file.is_file():
                z.write(file, file.name)
    r = c.post(
        "/api/v1/repositories/upload",
        files={"file": ("fixture.zip", archive.getvalue(), "application/zip")},
    )
    assert r.status_code == 201, r.text
    rid = r.json()["id"]
    sid = c.post(f"/api/v1/repositories/{rid}/scans", json={}).json()["id"]
    monkeypatch.setattr(tasks, "Session", sessions)
    tasks.scan_repository(sid)
    status = c.get(f"/api/v1/scans/{sid}").json()
    assert status["status"] == "completed", status
    findings = c.get(f"/api/v1/scans/{sid}/findings").json()
    assert {"semgrep", "gitleaks", "osv-scanner"} == {
        f["scanner"] for f in findings["items"]
    }
    assert "sk_test_51H8" not in str(findings)
    assert c.get(f"/api/v1/scans/{sid}/report?format=pdf").content.startswith(b"%PDF")
    assert not list(tmp_path.glob("scan-*"))
    assert c.get("/api/v1/dashboard").json()["findings"] == findings["total"]


def test_oversized_body_rejected(client):
    c, _ = client
    r = c.post(
        "/api/v1/auth/login", content=b"{}", headers={"content-length": "999999999"}
    )
    assert r.status_code == 413

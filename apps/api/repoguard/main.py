import asyncio, hashlib, json, secrets
from collections import Counter
from datetime import timezone
from pathlib import Path
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Request,
    Response,
    UploadFile,
    File as Upload,
    Query,
)
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from redis import Redis
from sqlalchemy import select, func, text
from sqlalchemy.inspection import inspect
from .config import settings
from .db import session, Session, engine
from .models import (
    User,
    Repository,
    Scan,
    File,
    Finding,
    ToolRun,
    Event,
    Audit,
    Analysis,
    Fix,
    LoginSession,
)
from .auth import current_user, hasher, issue, digest
from .safety import github_url, redact, extract_zip
from .tasks import scan_repository, validate_fix
from .ai import explain
from .patches import validate_patch
from .reports import pdf_report
from .body_limit import BodyLimit

app = FastAPI(title="RepoGuard AI", version="0.1.0")
app.add_middleware(BodyLimit, max_bytes=settings.max_upload_bytes + 65536)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
redis = Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)


def encode(row):
    return {
        c.key: (v.isoformat() if hasattr(v, "isoformat") else v)
        for c in inspect(row).mapper.column_attrs
        for v in [getattr(row, c.key)]
    }


@app.middleware("http")
async def guards(request: Request, call_next):
    if request.method == "POST":
        origin = request.headers.get("origin")
        if request.cookies.get("rg_session") and origin != settings.frontend_origin:
            return JSONResponse({"detail": "Origin validation failed"}, 403)
        key = hashlib.sha256(
            (request.client.host + request.url.path).encode()
        ).hexdigest()
        try:
            count = redis.eval(
                "local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n",
                1,
                "rate:" + key,
            )
            if count > 20:
                return JSONResponse({"detail": "Rate limit exceeded"}, 429)
        except Exception:
            return JSONResponse({"detail": "Rate limiter unavailable"}, 503)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


class Credentials(BaseModel):
    email: str = Field(
        min_length=5, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    password: str = Field(min_length=12, max_length=128)


class RepoInput(BaseModel):
    url: str = Field(max_length=300)


class ScanInput(BaseModel):
    full_history: bool = False


def owned_repo(db, id, user):
    r = db.scalar(
        select(Repository).where(Repository.id == id, Repository.user_id == user.id)
    )
    if not r:
        raise HTTPException(404, "Repository not found")
    return r


def owned_scan(db, id, user):
    s = db.get(Scan, id)
    if not s:
        raise HTTPException(404, "Scan not found")
    owned_repo(db, s.repository_id, user)
    return s


def owned_finding(db, id, user):
    f = db.get(Finding, id)
    if not f:
        raise HTTPException(404, "Finding not found")
    owned_scan(db, f.scan_id, user)
    return f


P = "/api/v1"


@app.post(P + "/auth/register", status_code=201)
def register(body: Credentials, response: Response, db=Depends(session)):
    email = body.email.lower().strip()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Account unavailable")
    u = User(email=email, password_hash=hasher.hash(body.password))
    db.add(u)
    db.commit()
    issue(db, u, response)
    return {"id": u.id, "email": u.email}


@app.post(P + "/auth/login")
def login(body: Credentials, response: Response, db=Depends(session)):
    u = db.scalar(select(User).where(User.email == body.email.lower().strip()))
    try:
        if not u:
            hasher.verify(hasher.hash("invalid-account-dummy"), body.password)
            raise ValueError()
        hasher.verify(u.password_hash, body.password)
    except Exception:
        raise HTTPException(401, "Invalid credentials")
    issue(db, u, response)
    return {"id": u.id, "email": u.email}


@app.post(P + "/auth/logout")
def logout(
    request: Request, response: Response, u=Depends(current_user), db=Depends(session)
):
    s = db.scalar(
        select(LoginSession).where(
            LoginSession.token_hash == digest(request.cookies.get("rg_session", ""))
        )
    )
    if s:
        db.delete(s)
        db.commit()
    response.delete_cookie("rg_session", path="/")
    return {"ok": True}


@app.get(P + "/auth/me")
def me(u=Depends(current_user)):
    return {"id": u.id, "email": u.email}


@app.post(P + "/repositories", status_code=201)
def create_repo(body: RepoInput, u=Depends(current_user), db=Depends(session)):
    try:
        url = github_url(body.url)
    except ValueError as e:
        raise HTTPException(422, str(e))
    r = Repository(
        user_id=u.id, name=url.split("github.com/")[1].removesuffix(".git"), url=url
    )
    db.add(r)
    db.flush()
    db.add(Audit(user_id=u.id, action="repository.create", resource_id=r.id))
    db.commit()
    return encode(r)


@app.post(P + "/repositories/upload", status_code=201)
async def upload(
    file: UploadFile = Upload(...), u=Depends(current_user), db=Depends(session)
):
    import tempfile, shutil

    folder = Path(settings.workspace) / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (secrets.token_hex(24) + ".zip")
    size = 0
    try:
        with path.open("xb") as dest:
            while chunk := await file.read(65536):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise ValueError("Upload size limit")
                dest.write(chunk)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            extract_zip(path, tmp)
        r = Repository(
            user_id=u.id,
            name=Path(file.filename or "upload.zip").name[:255],
            upload_path=str(path),
        )
        db.add(r)
        db.commit()
        return encode(r) | {"upload_path": None}
    except Exception:
        path.unlink(missing_ok=True)
        raise HTTPException(422, "Invalid, unsafe or oversized ZIP")


@app.get(P + "/repositories")
def repositories(u=Depends(current_user), db=Depends(session)):
    return [
        encode(r) | {"upload_path": None}
        for r in db.scalars(
            select(Repository)
            .where(Repository.user_id == u.id)
            .order_by(Repository.created_at.desc())
            .limit(500)
        )
    ]


@app.get(P + "/repositories/{id}")
def repository(id: str, u=Depends(current_user), db=Depends(session)):
    r = owned_repo(db, id, u)
    return encode(r) | {
        "upload_path": None,
        "scans": [
            encode(s)
            for s in db.scalars(
                select(Scan)
                .where(Scan.repository_id == id)
                .order_by(Scan.created_at.desc())
            )
        ],
    }


@app.get(P + "/repositories/{id}/files")
def files(
    id: str,
    scan_id: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    u=Depends(current_user),
    db=Depends(session),
):
    owned_repo(db, id, u)
    s = (
        owned_scan(db, scan_id, u)
        if scan_id
        else db.scalar(
            select(Scan)
            .where(Scan.repository_id == id)
            .order_by(Scan.created_at.desc())
        )
    )
    if not s:
        return []
    if s.repository_id != id:
        raise HTTPException(404)
    return [
        encode(f)
        for f in db.scalars(
            select(File).where(File.scan_id == s.id).offset(offset).limit(limit)
        )
    ]


@app.post(P + "/repositories/{id}/scans", status_code=202)
def start(id: str, body: ScanInput, u=Depends(current_user), db=Depends(session)):
    r = owned_repo(db, id, u)
    db.execute(select(Repository.id).where(Repository.id == id).with_for_update())
    if db.scalar(
        select(Scan).where(
            Scan.repository_id == id,
            Scan.status.in_(["queued", "ingesting", "scanning"]),
        )
    ):
        raise HTTPException(409, "Scan already active")
    s = Scan(repository_id=r.id, full_history=body.full_history)
    db.add(s)
    db.flush()
    db.add(Audit(user_id=u.id, action="scan.create", resource_id=s.id))
    db.commit()
    try:
        scan_repository.delay(s.id)
    except Exception:
        s.status = "failed"
        s.error = "Queue unavailable"
        db.commit()
        raise HTTPException(503, "Queue unavailable")
    return encode(s)


@app.get(P + "/scans/{id}")
def scan(id: str, u=Depends(current_user), db=Depends(session)):
    s = owned_scan(db, id, u)
    return encode(s) | {
        "tools": [
            encode(t) for t in db.scalars(select(ToolRun).where(ToolRun.scan_id == id))
        ]
    }


@app.get(P + "/scans/{id}/events")
def events(id: str, request: Request, u=Depends(current_user), db=Depends(session)):
    owned_scan(db, id, u)

    async def stream():
        seen = set()
        for _ in range(900):
            if await request.is_disconnected():
                break
            with Session() as local:
                rows = local.scalars(
                    select(Event).where(Event.scan_id == id).order_by(Event.created_at)
                ).all()
                for row in rows:
                    if row.id not in seen:
                        seen.add(row.id)
                        yield (
                            "id: "
                            + row.id
                            + "\ndata: "
                            + json.dumps(encode(row))
                            + "\n\n"
                        )
                s = local.get(Scan, id)
                if s.status in ["completed", "partial", "failed"]:
                    yield "event: done\ndata: {}\n\n"
                    break
            yield ": heartbeat\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        stream(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


@app.get(P + "/scans/{id}/findings")
def findings(
    id: str,
    severity: str | None = None,
    scanner: str | None = None,
    q: str = "",
    path: str = "",
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    u=Depends(current_user),
    db=Depends(session),
):
    owned_scan(db, id, u)
    stmt = select(Finding).where(Finding.scan_id == id)
    if severity:
        stmt = stmt.where(Finding.severity == severity)
    if scanner:
        stmt = stmt.where(Finding.scanner == scanner)
    if q:
        stmt = stmt.where(Finding.title.ilike("%" + q + "%"))
    if path:
        stmt = stmt.where(Finding.path.ilike("%" + path + "%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    return {
        "total": total,
        "items": [
            encode(f)
            for f in db.scalars(
                stmt.order_by(Finding.path, Finding.line).offset(offset).limit(limit)
            )
        ],
    }


@app.get(P + "/findings/{id}")
def finding(id: str, u=Depends(current_user), db=Depends(session)):
    f = owned_finding(db, id, u)
    return encode(f) | {
        "analyses": [
            encode(a)
            for a in db.scalars(select(Analysis).where(Analysis.finding_id == id))
        ],
        "fixes": [
            encode(a) for a in db.scalars(select(Fix).where(Fix.finding_id == id))
        ],
    }


@app.post(P + "/findings/{id}/explain")
async def explanation(id: str, u=Depends(current_user), db=Depends(session)):
    f = owned_finding(db, id, u)
    cached = db.scalar(
        select(Analysis).where(
            Analysis.finding_id == id,
            Analysis.model == settings.ai_model,
            Analysis.provider == settings.ai_provider,
        )
    )
    if cached:
        return encode(cached)
    try:
        result = await explain(f)
    except Exception:
        raise HTTPException(
            503,
            "AI unavailable or response failed validation; verify server provider configuration",
        )
    a = Analysis(
        finding_id=id,
        provider=settings.ai_provider,
        model=settings.ai_model,
        content=result.model_dump(),
    )
    db.add(a)
    db.add(Audit(user_id=u.id, action="finding.explain", resource_id=id))
    db.commit()
    return encode(a)


@app.post(P + "/findings/{id}/suggest-fix")
async def fix(id: str, u=Depends(current_user), db=Depends(session)):
    f = owned_finding(db, id, u)
    a = await explanation(id, u, db)
    patch = a["content"]["patch"]
    try:
        validation = validate_patch(patch, f.path)
    except ValueError as e:
        raise HTTPException(422, str(e))
    item = Fix(finding_id=id, patch=patch, validation=validation)
    db.add(item)
    db.commit()
    if patch:
        item.validation = {**validation, "application": "queued"}
        db.commit()
        try:
            validate_fix.delay(item.id)
        except Exception:
            item.validation = {**validation, "application": "queue_failed"}
            db.commit()
    return encode(item)


@app.get(P + "/scans/{id}/compare/{other_id}")
def compare(id: str, other_id: str, u=Depends(current_user), db=Depends(session)):
    old = owned_scan(db, id, u)
    new = owned_scan(db, other_id, u)
    if old.repository_id != new.repository_id:
        raise HTTPException(422, "Compare scans of the same repository")
    a = {
        f.fingerprint: f
        for f in db.scalars(select(Finding).where(Finding.scan_id == id))
    }
    b = {
        f.fingerprint: f
        for f in db.scalars(select(Finding).where(Finding.scan_id == other_id))
    }
    # Conservative: absence is never proof of resolution; scanner/file coverage can vary.
    return {
        "new": [encode(b[k]) for k in b.keys() - a.keys()],
        "recurring": [encode(b[k]) for k in a.keys() & b.keys()],
        "resolved": [],
        "not_observed": [encode(a[k]) for k in a.keys() - b.keys()],
        "severity_changes": [
            {"fingerprint": k, "from": a[k].severity, "to": b[k].severity}
            for k in a.keys() & b.keys()
            if a[k].severity != b[k].severity
        ],
        "limitations": [
            "Absent findings are not automatically resolved; exact per-rule equivalent coverage has not been established. Line-based fingerprints may change when code moves."
        ],
    }


@app.get(P + "/scans/{id}/report")
def report(
    id: str,
    format: str = Query("json", pattern="^(json|pdf)$"),
    u=Depends(current_user),
    db=Depends(session),
):
    s = owned_scan(db, id, u)
    r = owned_repo(db, s.repository_id, u)
    fs = db.scalars(select(Finding).where(Finding.scan_id == id)).all()
    data = {
        "repository": {"name": r.name, "url": r.url},
        "scan": encode(s),
        "tools": [
            encode(t) for t in db.scalars(select(ToolRun).where(ToolRun.scan_id == id))
        ],
        "findings": [encode(f) for f in fs],
        "analyses": [
            encode(a)
            for a in db.scalars(
                select(Analysis).join(Finding).where(Finding.scan_id == id)
            )
        ],
        "severity_summary": dict(Counter(f.severity for f in fs)),
        "limitations": s.exclusions
        + [
            "No scanner can establish absence of vulnerabilities.",
            "Bundled SAST rules are a limited baseline.",
            "Files scanned reports Semgrep measured coverage only; no cross-tool union is claimed.",
            "AI advice requires human review; patches do not run repository tests.",
        ],
    }
    if format == "pdf":
        return Response(
            pdf_report(data),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="repoguard-{id}.pdf"'
            },
        )
    return JSONResponse(
        data,
        headers={"Content-Disposition": f'attachment; filename="repoguard-{id}.json"'},
    )


@app.get(P + "/dashboard")
def dashboard(u=Depends(current_user), db=Depends(session)):
    repos = db.scalars(select(Repository).where(Repository.user_id == u.id)).all()
    ids = [r.id for r in repos]
    scans = db.scalars(
        select(Scan).where(Scan.repository_id.in_(ids)).order_by(Scan.created_at.desc())
    ).all()
    sids = [s.id for s in scans]
    fs = db.scalars(select(Finding).where(Finding.scan_id.in_(sids))).all()
    return {
        "repositories": len(repos),
        "scans": len(scans),
        "files_inventoried": sum(s.file_count for s in scans),
        "files_scanned": sum(s.files_scanned or 0 for s in scans),
        "coverage_unknown_scans": sum(s.files_scanned is None for s in scans),
        "findings": len(fs),
        "severity": dict(Counter(f.severity for f in fs)),
        "by_scanner": dict(Counter(f.scanner for f in fs)),
        "recent_scans": [encode(s) for s in scans[:20]],
        "trends": [
            {
                "date": s.created_at.isoformat(),
                "findings": sum(f.scan_id == s.id for f in fs),
            }
            for s in reversed(scans[:30])
        ],
        "scope": "All persisted scans, including recurring findings",
    }


@app.get(P + "/settings")
def config(u=Depends(current_user)):
    return {
        "ai_provider": settings.ai_provider,
        "ai_model": settings.ai_model,
        "ai_configured": bool(settings.ai_api_key),
        "max_repo_bytes": settings.max_repo_bytes,
        "max_files": settings.max_files,
        "patch_execution_enabled": False,
        "patch_static_validation_enabled": True,
    }


@app.get("/health/live")
@app.get(P + "/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
@app.get(P + "/health/ready")
def ready():
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        redis.ping()
        return {"status": "ready"}
    except Exception:
        raise HTTPException(503, "Database or queue unavailable")

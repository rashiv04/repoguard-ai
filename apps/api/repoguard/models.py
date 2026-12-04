import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    String,
    ForeignKey,
    DateTime,
    Integer,
    JSON,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base


def now():
    return datetime.now(timezone.utc)


class Identity:
    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Identity, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)


class LoginSession(Identity, Base):
    __tablename__ = "login_sessions"
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Repository(Identity, Base):
    __tablename__ = "repositories"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    url: Mapped[str | None] = mapped_column(Text)
    upload_path: Mapped[str | None] = mapped_column(Text)


class Scan(Identity, Base):
    __tablename__ = "scans"
    repository_id: Mapped[str] = mapped_column(
        ForeignKey("repositories.id"), index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="queued", index=True)
    full_history: Mapped[bool] = mapped_column(default=False)
    commit_sha: Mapped[str | None] = mapped_column(String(64))
    branch: Mapped[str | None] = mapped_column(Text)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    file_count: Mapped[int] = mapped_column(Integer, default=0)
    files_scanned: Mapped[int | None] = mapped_column(Integer)
    exclusions: Mapped[list] = mapped_column(JSON, default=list)
    error: Mapped[str | None] = mapped_column(Text)


class ToolRun(Identity, Base):
    __tablename__ = "scan_tool_runs"
    __table_args__ = (UniqueConstraint("scan_id", "tool"),)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    tool: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30))
    version: Mapped[str | None] = mapped_column(Text)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    coverage: Mapped[dict] = mapped_column(JSON, default=dict)
    error: Mapped[str | None] = mapped_column(Text)


class File(Identity, Base):
    __tablename__ = "file_inventory"
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    path: Mapped[str] = mapped_column(Text)
    size: Mapped[int] = mapped_column(Integer)
    language: Mapped[str] = mapped_column(String(30))
    manifest: Mapped[bool] = mapped_column(default=False)
    excluded: Mapped[str | None] = mapped_column(Text)


class Finding(Identity, Base):
    __tablename__ = "findings"
    __table_args__ = (UniqueConstraint("scan_id", "fingerprint"),)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    scanner: Mapped[str] = mapped_column(String(30))
    rule_id: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(Text)
    path: Mapped[str] = mapped_column(Text)
    line: Mapped[int | None] = mapped_column(Integer)
    evidence: Mapped[str] = mapped_column(Text, default="")
    details: Mapped[dict] = mapped_column(JSON, default=dict)


class Analysis(Identity, Base):
    __tablename__ = "ai_analyses"
    finding_id: Mapped[str] = mapped_column(ForeignKey("findings.id"), index=True)
    provider: Mapped[str] = mapped_column(String(30))
    model: Mapped[str] = mapped_column(Text)
    content: Mapped[dict] = mapped_column(JSON)


class Fix(Identity, Base):
    __tablename__ = "fix_suggestions"
    finding_id: Mapped[str] = mapped_column(ForeignKey("findings.id"), index=True)
    patch: Mapped[str] = mapped_column(Text)
    validation: Mapped[dict] = mapped_column(JSON)


class Event(Identity, Base):
    __tablename__ = "scan_events"
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    message: Mapped[str] = mapped_column(Text)


class Audit(Identity, Base):
    __tablename__ = "audit_logs"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(100))
    resource_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False))

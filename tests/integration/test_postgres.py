import os
import pytest


@pytest.mark.skipif(
    os.getenv("RG_TEST_POSTGRES") != "1", reason="Requires migrated real PostgreSQL"
)
def test_postgres_transaction():
    from repoguard.db import Session
    from repoguard.models import User, Repository, Scan, Finding
    from sqlalchemy import select, text
    import uuid

    with Session() as db:
        assert db.bind.dialect.name == "postgresql"
        assert db.execute(text("SELECT version()")).scalar().startswith("PostgreSQL")
        u = User(email=f"{uuid.uuid4()}@integration.test", password_hash="not-a-login")
        db.add(u)
        db.flush()
        r = Repository(user_id=u.id, name="database-test")
        db.add(r)
        db.flush()
        s = Scan(repository_id=r.id, status="completed")
        db.add(s)
        db.flush()
        f = Finding(
            scan_id=s.id,
            fingerprint="a" * 64,
            scanner="semgrep",
            rule_id="integration",
            severity="high",
            title="Database round trip",
            path="fixture.py",
        )
        db.add(f)
        db.flush()
        db.expire_all()
        assert db.scalar(select(Finding).where(Finding.id == f.id)).severity == "high"
        db.rollback()

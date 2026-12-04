import hashlib, secrets
from datetime import timedelta, timezone
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from .db import session
from .models import LoginSession, User, now
from .config import settings

hasher = PasswordHasher()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(request: Request, db=Depends(session)):
    token = request.cookies.get("rg_session", "")
    auth = db.scalar(
        select(LoginSession).where(LoginSession.token_hash == digest(token))
    )
    if not auth or auth.expires_at.replace(tzinfo=timezone.utc) < now():
        raise HTTPException(401, "Authentication required")
    return db.get(User, auth.user_id)


def issue(db, user, response):
    token = secrets.token_urlsafe(48)
    db.add(
        LoginSession(
            user_id=user.id,
            token_hash=digest(token),
            expires_at=now() + timedelta(hours=settings.session_hours),
        )
    )
    db.commit()
    response.set_cookie(
        "rg_session",
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.session_hours * 3600,
        path="/",
    )

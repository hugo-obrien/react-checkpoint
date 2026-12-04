import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt
from fastapi import Response
from sqlalchemy.orm import Session

from .config import settings
from .models import Session as RevokedSession


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(subject_id: uuid.UUID, role: str) -> tuple[str, dict[str, Any]]:
    """Return (encoded_token, payload). Payload contains jti used for revoke."""
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=settings.jwt_expires_days)
    payload = {
        "sub": str(subject_id),
        "role": role,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, payload


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        options={"verify_exp": True},
    )


def jwt_expiry_delta() -> timedelta:
    return timedelta(days=settings.jwt_expires_days)


def token_issued_on(payload: dict[str, Any]) -> datetime:
    """Timestamp of when the token was issued, as aware UTC datetime.

    PyJWT decodes the `iat`/`exp` claims into epoch-seconds ints, so convert
    when needed instead of assuming a datetime.
    """
    iat = payload["iat"]
    if isinstance(iat, datetime):
        return iat.replace(tzinfo=timezone.utc).astimezone(timezone.utc)
    return datetime.fromtimestamp(int(iat), tz=timezone.utc)


def needs_reissue(payload: dict[str, Any], now: datetime) -> bool:
    """True if the token was issued on an earlier calendar day than `now`.

    Sliding session: once the user is active on a new day, we reissue the
    token with a fresh jti and a fresh full-term expiry, so an active user
    never gets logged out at the fixed 7-day mark.
    """
    return token_issued_on(payload).date() < now.date()


def set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=int(jwt_expiry_delta().total_seconds()),
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.cookie_name, path="/")


def issue_session(db: Session, subject_id: uuid.UUID, role: str, token: str) -> None:
    payload = decode_access_token(token)
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    db.add(
        RevokedSession(
            jti=payload["jti"],
            subject_id=subject_id,
            role=role,
            expires_at=expires_at,
            revoked=False,
        )
    )
    db.commit()


def revoke_jti(db: Session, jti: str) -> None:
    """Mark the session with the given jti revoked (server-side logout)."""
    if not jti:
        return
    revoked = db.query(RevokedSession).filter(RevokedSession.jti == jti).first()
    if revoked is not None:
        revoked.revoked = True
        db.commit()


def maybe_reissue_session(
    response: Response,
    payload: dict[str, Any],
    db: Session,
) -> None:
    """Sliding expiry: if the current token was issued on a previous day,
    issue a new token (fresh jti, fresh full-term expiry) and revoke the old
    session so the stale token cannot be replayed. Call before the response
    is returned from any authenticated route.
    """
    if not needs_reissue(payload, datetime.now(timezone.utc)):
        return
    subject_id = uuid.UUID(payload["sub"])
    role = payload["role"]
    token, new_payload = create_access_token(subject_id, role)
    revoke_jti(db, payload["jti"])
    issue_session(db, subject_id, role, token)
    set_auth_cookie(response, token)

from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import Admin, Session as RevokedSession, User
from .security import decode_access_token, maybe_reissue_session


class NotAuthenticatedError(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_token_from_cookie(request: Request) -> Optional[str]:
    return request.cookies.get(settings.cookie_name)


def _verify_token(token: str, db: Session, role: str):
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise NotAuthenticatedError()
    except jwt.InvalidTokenError:
        raise NotAuthenticatedError()

    if payload.get("role") != role or payload.get("type") != "access":
        raise NotAuthenticatedError()

    jti = payload.get("jti")
    if jti:
        revoked = db.query(RevokedSession).filter(RevokedSession.jti == jti).first()
        if revoked is not None and revoked.revoked:
            raise NotAuthenticatedError()

    return payload


def current_user(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> User:
    token = get_token_from_cookie(request)
    if not token:
        raise NotAuthenticatedError()

    payload = _verify_token(token, db, "user")
    user = db.get(User, payload["sub"])
    if not user:
        raise NotAuthenticatedError()

    # Sliding expiry: reissue the token when the user is active on a new day.
    maybe_reissue_session(response, payload, db)
    return user


def current_admin(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> Admin:
    token = get_token_from_cookie(request)
    if not token:
        raise NotAuthenticatedError()

    payload = _verify_token(token, db, "admin")
    admin = db.get(Admin, payload["sub"])
    if not admin:
        raise NotAuthenticatedError()

    # Sliding expiry: reissue the token when the admin is active on a new day.
    maybe_reissue_session(response, payload, db)
    return admin

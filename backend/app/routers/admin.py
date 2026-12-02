from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..config import settings
from ..csrf import set_csrf_cookie
from ..database import get_db
from ..deps import current_admin
from ..models import Admin, Session as RevokedSession, User
from ..schemas import (
    AdminLoginResponse,
    AdminOut,
    LoginIn,
    OkResponse,
    UserOut,
)
from ..security import (
    create_access_token,
    decode_access_token,
    hash_password,
    jwt_expiry_delta,
    verify_password,
)
from pydantic import BaseModel, Field

router = APIRouter(prefix="/admin", tags=["admin"])


class SetPasswordIn(BaseModel):
    new_password: str = Field(min_length=4, max_length=128)


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        max_age=int(jwt_expiry_delta().total_seconds()),
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path="/",
    )


def _clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.cookie_name, path="/")


def _issue_session(db: Session, subject_id: UUID, role: str, token: str) -> None:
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


def _to_admin_out(admin: Admin) -> AdminOut:
    return AdminOut(id=str(admin.id), login=admin.login, created_at=admin.created_at)


def _to_user_out(user: User) -> UserOut:
    return UserOut(id=str(user.id), login=user.login, created_at=user.created_at)


@router.post("/auth/login", response_model=AdminLoginResponse)
def admin_login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(Admin.login == body.login).first()
    if not admin or not verify_password(body.password, admin.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token, _ = create_access_token(admin.id, "admin")
    _issue_session(db, admin.id, "admin", token)
    _set_auth_cookie(response, token)
    set_csrf_cookie(response)
    return AdminLoginResponse(admin=_to_admin_out(admin))


@router.post("/auth/logout", response_model=OkResponse)
def admin_logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(settings.cookie_name)
    if token:
        try:
            payload = decode_access_token(token)
            jti = payload.get("jti")
            if jti:
                revoked = db.query(RevokedSession).filter(RevokedSession.jti == jti).first()
                if revoked is not None:
                    revoked.revoked = True
                    db.commit()
        except Exception:
            pass
    _clear_auth_cookie(response)
    response.delete_cookie(key=settings.csrf_cookie_name, path="/")
    return OkResponse(ok=True)


@router.get("/me", response_model=AdminOut)
def admin_me(admin: Admin = Depends(current_admin)):
    return _to_admin_out(admin)


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), admin: Admin = Depends(current_admin)):
    return [_to_user_out(u) for u in db.query(User).order_by(User.created_at.asc()).all()]


@router.post("/users/{user_id}/password", response_model=OkResponse)
def set_user_password(
    user_id: UUID,
    body: SetPasswordIn,
    db: Session = Depends(get_db),
    admin: Admin = Depends(current_admin),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="User not found")

    user.password_hash = hash_password(body.new_password)
    db.add(user)
    db.commit()
    return OkResponse(ok=True)

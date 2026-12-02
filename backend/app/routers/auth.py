from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..config import settings
from ..csrf import set_csrf_cookie
from ..database import get_db
from ..deps import current_user
from ..models import Session as RevokedSession, User
from ..schemas import (
    ChangePasswordIn,
    LoginIn,
    LoginResponse,
    OkResponse,
    RegisterIn,
    RegisterResponse,
    UserOut,
)
from ..security import (
    create_access_token,
    decode_access_token,
    hash_password,
    jwt_expiry_delta,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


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


def _to_user_out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        login=user.login,
        created_at=user.created_at,
    )


@router.post("/register", response_model=RegisterResponse)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db)):
    exists = db.query(User).filter(User.login == body.login).first()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Login already taken")

    user = User(login=body.login, password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)

    token, _ = create_access_token(user.id, "user")
    _issue_session(db, user.id, "user", token)
    _set_auth_cookie(response, token)
    set_csrf_cookie(response)
    return RegisterResponse(user=_to_user_out(user))


@router.post("/login", response_model=LoginResponse)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.login == body.login).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token, _ = create_access_token(user.id, "user")
    _issue_session(db, user.id, "user", token)
    _set_auth_cookie(response, token)
    set_csrf_cookie(response)
    return LoginResponse(user=_to_user_out(user))


@router.post("/logout", response_model=OkResponse)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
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


@router.post("/change-password", response_model=OkResponse)
def change_password(
    body: ChangePasswordIn,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if not verify_password(body.old_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Old password is incorrect")

    user.password_hash = hash_password(body.new_password)
    db.add(user)
    db.commit()
    return OkResponse(ok=True)

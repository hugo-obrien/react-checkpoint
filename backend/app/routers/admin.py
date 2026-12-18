from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..config import settings
from ..csrf import set_csrf_cookie
from ..database import get_db
from ..deps import current_admin
from ..models import Admin, User
from ..schemas import (
    AdminLoginResponse,
    AdminOut,
    LoginIn,
    OkResponse,
    UserOut,
)
from ..security import (
    clear_auth_cookie,
    create_access_token,
    decode_access_token,
    hash_password,
    issue_session,
    revoke_jti,
    set_auth_cookie,
    verify_password,
)
from pydantic import BaseModel, Field

router = APIRouter(prefix="/admin", tags=["admin"])


class SetPasswordIn(BaseModel):
    new_password: str = Field(min_length=4, max_length=128)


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
    issue_session(db, admin.id, "admin", token)
    set_auth_cookie(response, token)
    set_csrf_cookie(response)
    return AdminLoginResponse(admin=_to_admin_out(admin))


@router.post("/auth/logout", response_model=OkResponse)
def admin_logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(settings.cookie_name)
    if token:
        try:
            payload = decode_access_token(token)
            revoke_jti(db, payload.get("jti"))
        except Exception:
            pass
    clear_auth_cookie(response)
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

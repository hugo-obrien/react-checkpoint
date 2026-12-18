from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from ..config import settings
from ..csrf import set_csrf_cookie
from ..database import get_db
from ..deps import current_user
from ..models import User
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
    clear_auth_cookie,
    create_access_token,
    decode_access_token,
    hash_password,
    issue_session,
    revoke_jti,
    set_auth_cookie,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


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
    issue_session(db, user.id, "user", token)
    set_auth_cookie(response, token)
    set_csrf_cookie(response)
    return RegisterResponse(user=_to_user_out(user))


@router.post("/login", response_model=LoginResponse)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.login == body.login).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token, _ = create_access_token(user.id, "user")
    issue_session(db, user.id, "user", token)
    set_auth_cookie(response, token)
    set_csrf_cookie(response)
    return LoginResponse(user=_to_user_out(user))


@router.post("/logout", response_model=OkResponse)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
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

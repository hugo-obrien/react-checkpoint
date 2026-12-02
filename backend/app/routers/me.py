from fastapi import APIRouter, Depends

from ..deps import current_user
from ..models import User
from ..schemas import UserOut

router = APIRouter(tags=["user"])


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(id=str(user.id), login=user.login, created_at=user.created_at)

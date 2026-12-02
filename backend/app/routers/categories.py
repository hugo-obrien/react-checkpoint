from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Category, Record, User
from ..schemas import (
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
    OkResponse,
)

router = APIRouter(prefix="/categories", tags=["categories"])


def _get_owned_category(db: Session, category_id: int, user: User) -> Category:
    category = db.get(Category, category_id)
    if not category or category.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Category not found")
    return category


@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return (
        db.query(Category)
        .filter(Category.owner_id == user.id, Category.is_deleted.is_(False))
        .order_by(Category.created_at.asc())
        .all()
    )


@router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    body: CategoryCreate, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    category = Category(name=body.name, color=body.color, owner_id=user.id)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.patch("/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int,
    body: CategoryUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    category = _get_owned_category(db, category_id, user)
    if body.name is not None:
        category.name = body.name
    if body.color is not None:
        category.color = body.color
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", response_model=OkResponse)
def delete_category(
    category_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    category = _get_owned_category(db, category_id, user)
    category.is_deleted = True
    db.add(category)

    # Soft-delete all active records of this category.
    now = date.today()
    for record in db.query(Record).filter(
        Record.category_id == category.id, Record.is_deleted.is_(False)
    ):
        record.is_deleted = True
        db.add(record)

    db.commit()
    return OkResponse(ok=True)


@router.post("/{category_id}/restore", response_model=OkResponse)
def restore_category(
    category_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    category = db.get(Category, category_id)
    if not category or category.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Category not found")

    category.is_deleted = False
    db.add(category)

    # Restore active-by-owner records of this category; pass owner_id.
    for record in db.query(Record).filter(
        Record.category_id == category.id, Record.owner_id == user.id
    ):
        record.is_deleted = False
        db.add(record)

    db.commit()
    return OkResponse(ok=True)

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Category, Record, User
from ..schemas import OkResponse, RecordCreate, RecordOut, RecordUpdate

router = APIRouter(prefix="/records", tags=["records"])


MAX_ACTIVE_CLEANUP_DAYS = 30


def _cleanup_expired(db: Session, user_id) -> None:
    """Lazily purge records soft-deleted longer than 30 days from their record date."""
    cutoff = date.today() - timedelta(days=MAX_ACTIVE_CLEANUP_DAYS)
    expired = (
        db.query(Record)
        .filter(
            Record.owner_id == user_id,
            Record.is_deleted.is_(True),
            Record.date < cutoff,
        )
        .all()
    )
    for record in expired:
        db.delete(record)
    if expired:
        db.commit()


def _get_owned_record(db: Session, record_id: int, user: User) -> Record:
    record = db.get(Record, record_id)
    if not record or record.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Record not found")
    return record


def _ensure_category_owned(db: Session, category_id: int, user: User) -> Category:
    category = db.get(Category, category_id)
    if not category or category.owner_id != user.id or category.is_deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Category not found")
    return category


@router.get("", response_model=list[RecordOut])
def list_records(
    category_id: int | None = Query(default=None),
    from_: date | None = Query(default=None, alias="from"),
    to: date | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    _cleanup_expired(db, user.id)
    query = db.query(Record).filter(Record.owner_id == user.id)
    if category_id is not None:
        query = query.filter(Record.category_id == category_id)
    if from_ is not None:
        query = query.filter(Record.date >= from_)
    if to is not None:
        query = query.filter(Record.date <= to)
    # Only return active (non-deleted) records to the UI.
    query = query.filter(Record.is_deleted.is_(False))
    return query.order_by(Record.date.asc()).all()


@router.post("", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def create_record(
    body: RecordCreate, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    _cleanup_expired(db, user.id)
    _ensure_category_owned(db, body.category_id, user)

    # Enforce unique (date, category_id) among active records.
    existing = (
        db.query(Record)
        .filter(
            Record.owner_id == user.id,
            Record.category_id == body.category_id,
            Record.date == body.date,
            Record.is_deleted.is_(False),
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="A record already exists for this date and category"
        )

    record = Record(
        date=body.date,
        category_id=body.category_id,
        balance=body.balance,
        deposit=body.deposit,
        withdrawal=body.withdrawal,
        owner_id=user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.patch("/{record_id}", response_model=RecordOut)
def update_record(
    record_id: int,
    body: RecordUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    _cleanup_expired(db, user.id)
    record = _get_owned_record(db, record_id, user)

    new_category_id = body.category_id if body.category_id is not None else record.category_id
    new_date = body.date if body.date is not None else record.date
    _ensure_category_owned(db, new_category_id, user)

    # Uniqueness check on (date, category_id) among active records, excluding self.
    if record.category_id != new_category_id or record.date != new_date:
        existing = (
            db.query(Record)
            .filter(
                Record.owner_id == user.id,
                Record.category_id == new_category_id,
                Record.date == new_date,
                Record.is_deleted.is_(False),
                Record.id != record.id,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail="A record already exists for this date and category",
            )

    if body.category_id is not None:
        record.category_id = body.category_id
    if body.date is not None:
        record.date = body.date
    if body.balance is not None:
        record.balance = body.balance
    if body.deposit is not None:
        record.deposit = body.deposit
    if body.withdrawal is not None:
        record.withdrawal = body.withdrawal

    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.delete("/{record_id}", response_model=OkResponse)
def delete_record(
    record_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    record = _get_owned_record(db, record_id, user)
    record.is_deleted = True
    db.add(record)
    db.commit()
    return OkResponse(ok=True)

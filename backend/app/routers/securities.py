import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Security, SecurityRecord, User
from ..schemas import (
    ChartPoint,
    Period,
    SecuritiesAnalyticsResponse,
    SecurityOut,
    SecurityRecordCreate,
    SecurityRecordOut,
    SecurityRecordUpdate,
    SecuritySeries,
    SecuritiesImportResult,
)
from .analytics import PRESETS, _in_range, _interpolate_days, _resolve_period

router = APIRouter(prefix="/securities", tags=["securities"])

CSV_COLUMNS = ["date", "security_name", "quantity", "price"]
MAX_IMPORT_BYTES = 1_000_000

SECURITY_COLORS = [
    "#2563eb",
    "#16a34a",
    "#db2777",
    "#ea580c",
    "#7c3aed",
    "#0891b2",
    "#ca8a04",
]


def _to_record_out(record: SecurityRecord, security_name: str) -> SecurityRecordOut:
    return SecurityRecordOut(
        id=record.id,
        date=record.date,
        security_id=record.security_id,
        security_name=security_name,
        quantity=record.quantity,
        price=record.price,
        owner_id=str(record.owner_id),
    )


def _get_or_create_security(db: Session, user: User, name: str) -> Security:
    security = (
        db.query(Security)
        .filter(
            Security.owner_id == user.id,
            func.lower(Security.name) == name.lower(),
        )
        .first()
    )
    if security:
        return security

    count = db.query(Security).filter(Security.owner_id == user.id).count()
    security = Security(
        name=name,
        color=SECURITY_COLORS[count % len(SECURITY_COLORS)],
        owner_id=user.id,
    )
    db.add(security)
    db.flush()
    return security


@router.get("/types", response_model=list[SecurityOut])
def list_security_types(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return (
        db.query(Security)
        .filter(Security.owner_id == user.id)
        .order_by(Security.created_at.asc(), Security.id.asc())
        .all()
    )


@router.get("/records", response_model=list[SecurityRecordOut])
def list_security_records(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = (
        db.query(SecurityRecord, Security.name)
        .join(Security, Security.id == SecurityRecord.security_id)
        .filter(SecurityRecord.owner_id == user.id)
        .order_by(SecurityRecord.date.desc(), SecurityRecord.id.desc())
        .all()
    )
    return [_to_record_out(record, name) for record, name in rows]


@router.post("/records", response_model=SecurityRecordOut, status_code=status.HTTP_201_CREATED)
def create_security_record(
    body: SecurityRecordCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    security = _get_or_create_security(db, user, body.security_name)

    existing = (
        db.query(SecurityRecord)
        .filter(
            SecurityRecord.security_id == security.id,
            SecurityRecord.date == body.date,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail="A record already exists for this date and security",
        )

    record = SecurityRecord(
        date=body.date,
        security_id=security.id,
        quantity=body.quantity,
        price=body.price,
        owner_id=user.id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_record_out(record, security.name)


@router.patch("/records/{record_id}", response_model=SecurityRecordOut)
def update_security_record(
    record_id: int,
    body: SecurityRecordUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    record = (
        db.query(SecurityRecord)
        .filter(SecurityRecord.id == record_id, SecurityRecord.owner_id == user.id)
        .first()
    )
    if not record:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Record not found")

    security = record.security
    if body.security_name is not None:
        security = _get_or_create_security(db, user, body.security_name)

    new_date = body.date if body.date is not None else record.date
    if new_date != record.date or security.id != record.security_id:
        existing = (
            db.query(SecurityRecord)
            .filter(
                SecurityRecord.security_id == security.id,
                SecurityRecord.date == new_date,
                SecurityRecord.id != record.id,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail="A record already exists for this date and security",
            )

    record.date = new_date
    record.security_id = security.id
    if body.quantity is not None:
        record.quantity = body.quantity
    if body.price is not None:
        record.price = body.price

    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_record_out(record, security.name)


@router.get("/export")
def export_security_records(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = (
        db.query(SecurityRecord, Security.name)
        .join(Security, Security.id == SecurityRecord.security_id)
        .filter(SecurityRecord.owner_id == user.id)
        .order_by(SecurityRecord.date.asc(), SecurityRecord.id.asc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for record, name in rows:
        writer.writerow(
            [
                record.date.isoformat(),
                name,
                format(record.quantity, "f"),
                format(record.price, "f"),
            ]
        )
    content = ("\ufeff" + buf.getvalue()).encode("utf-8")
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="securities.csv"'},
    )


@router.post("/import", response_model=SecuritiesImportResult)
async def import_security_records(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    data = await file.read()
    if len(data) > MAX_IMPORT_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="CSV file is too large")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, detail="CSV file must be UTF-8 encoded"
        )

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="CSV file is empty")
    reader.fieldnames = [name.strip() for name in reader.fieldnames]
    missing = [col for col in CSV_COLUMNS if col not in reader.fieldnames]
    if missing:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"CSV header must contain columns: {', '.join(CSV_COLUMNS)}",
        )

    parsed: list[tuple[date, str, Decimal, Decimal]] = []
    for row_number, row in enumerate(reader, start=2):
        date_str = (row.get("date") or "").strip()
        name = (row.get("security_name") or "").strip()
        quantity_str = (row.get("quantity") or "").strip()
        price_str = (row.get("price") or "").strip()

        try:
            record_date = date.fromisoformat(date_str)
        except ValueError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Row {row_number}: invalid date '{date_str}', expected YYYY-MM-DD",
            )
        if not name or len(name) > 255:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Row {row_number}: security_name must be 1..255 characters",
            )
        try:
            quantity = Decimal(quantity_str)
            price = Decimal(price_str)
        except InvalidOperation:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Row {row_number}: quantity and price must be numbers",
            )
        if (
            not quantity.is_finite()
            or not price.is_finite()
            or quantity < 0
            or price < 0
        ):
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Row {row_number}: quantity and price must be non-negative numbers",
            )
        parsed.append((record_date, name, quantity, price))

    created = 0
    updated = 0
    for record_date, name, quantity, price in parsed:
        security = _get_or_create_security(db, user, name)
        existing = (
            db.query(SecurityRecord)
            .filter(
                SecurityRecord.security_id == security.id,
                SecurityRecord.date == record_date,
            )
            .first()
        )
        if existing:
            existing.quantity = quantity
            existing.price = price
            db.add(existing)
            updated += 1
        else:
            record = SecurityRecord(
                date=record_date,
                security_id=security.id,
                quantity=quantity,
                price=price,
                owner_id=user.id,
            )
            db.add(record)
            db.flush()
            created += 1
    db.commit()
    return SecuritiesImportResult(created=created, updated=updated)


@router.get("/analytics", response_model=SecuritiesAnalyticsResponse)
def securities_analytics(
    preset: Optional[str] = Query(default=None),
    from_: Optional[date] = Query(default=None, alias="from"),
    to: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if preset and preset not in PRESETS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unknown preset: {preset}")

    resolved_from, resolved_to = _resolve_period(preset, from_, to)

    securities = (
        db.query(Security)
        .filter(Security.owner_id == user.id)
        .order_by(Security.created_at.asc(), Security.id.asc())
        .all()
    )
    records = (
        db.query(SecurityRecord)
        .filter(SecurityRecord.owner_id == user.id)
        .order_by(SecurityRecord.date.asc(), SecurityRecord.id.asc())
        .all()
    )
    per_security: dict[int, list[SecurityRecord]] = {}
    for record in records:
        per_security.setdefault(record.security_id, []).append(record)

    by_security: list[SecuritySeries] = []
    total_by_date: dict[date, Decimal] = {}
    flow_by_date: dict[date, Decimal] = {}

    for security in securities:
        sec_records = per_security.get(security.id)
        if not sec_records:
            continue

        prev_quantity = Decimal("0")
        cumulative_flow = Decimal("0")
        value_points: dict[date, Decimal] = {}
        flow_points: dict[date, Decimal] = {}

        for record in sec_records:
            quantity = Decimal(record.quantity)
            price = Decimal(record.price)
            # Flow increment = delta quantity * price on that date.
            cumulative_flow += (quantity - prev_quantity) * price
            prev_quantity = quantity

            if _in_range(record.date, resolved_from, resolved_to):
                value_points[record.date] = quantity * price
                flow_points[record.date] = cumulative_flow

        if not value_points:
            continue

        interpolated_values = _interpolate_days(resolved_from, resolved_to, value_points)
        interpolated_flows = _interpolate_days(resolved_from, resolved_to, flow_points)

        for d, value in interpolated_values:
            total_by_date[d] = total_by_date.get(d, Decimal("0")) + value
        for d, flow in interpolated_flows:
            flow_by_date[d] = flow_by_date.get(d, Decimal("0")) + flow

        by_security.append(
            SecuritySeries(
                security_id=security.id,
                name=security.name,
                color=security.color,
                points=[ChartPoint(date=d, value=float(v)) for d, v in interpolated_values],
            )
        )

    total_interpolated = _interpolate_days(resolved_from, resolved_to, total_by_date)
    flow_interpolated = _interpolate_days(resolved_from, resolved_to, flow_by_date)
    flow_map = dict(flow_interpolated)
    profit_points = [
        (d, value - flow_map.get(d, Decimal("0"))) for d, value in total_interpolated
    ]

    return SecuritiesAnalyticsResponse(
        period=Period(preset=preset, from_=resolved_from, to=resolved_to),
        by_security=by_security,
        total=[ChartPoint(date=d, value=float(v)) for d, v in total_interpolated],
        flows=[ChartPoint(date=d, value=float(v)) for d, v in flow_interpolated],
        profit=[ChartPoint(date=d, value=float(v)) for d, v in profit_points],
    )

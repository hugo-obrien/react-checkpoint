from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import Category, Record, User
from ..schemas import AnalyticsResponse, CategorySeries, ChartPoint, Period

router = APIRouter(prefix="/analytics", tags=["analytics"])

ALL_CATEGORIES_ID = 0
ALL_CATEGORIES_NAME = "Все категории"
ALL_CATEGORIES_COLOR = "#000000"
PRESETS = {
    "this_week",
    "this_month",
    "this_year",
    "last_7_days",
    "last_30_days",
    "last_365_days",
    "all_time",
}


def _in_range(d: date, from_: Optional[date], to: Optional[date]) -> bool:
    if from_ and d < from_:
        return False
    if to and d > to:
        return False
    return True


def _resolve_period(preset: Optional[str], from_: Optional[date], to: Optional[date]) -> tuple[date, date]:
    today = date.today()
    if preset:
        if preset == "this_week":
            return today - timedelta(days=today.weekday()), today
        if preset == "this_month":
            return today.replace(day=1), today
        if preset == "this_year":
            return today.replace(month=1, day=1), today
        if preset == "last_7_days":
            return today - timedelta(days=6), today
        if preset == "last_30_days":
            return today - timedelta(days=29), today
        if preset == "last_365_days":
            return today - timedelta(days=364), today
        if preset == "all_time":
            return date.min, today
    if from_ or to:
        return from_ or date.min, to or today
    # Default: last 30 days.
    return today - timedelta(days=29), today


@router.get("", response_model=AnalyticsResponse)
def analytics(
    preset: Optional[str] = Query(default=None),
    from_: Optional[date] = Query(default=None, alias="from"),
    to: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if preset and preset not in PRESETS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unknown preset: {preset}")

    resolved_from, resolved_to = _resolve_period(preset, from_, to)

    # Lazy cleanup of expired soft-deleted records.
    cutoff = date.today() - timedelta(days=30)
    expired = (
        db.query(Record)
        .filter(Record.owner_id == user.id, Record.is_deleted.is_(True), Record.date < cutoff)
        .all()
    )
    for r in expired:
        db.delete(r)
    if expired:
        db.commit()

    categories = (
        db.query(Category).filter(Category.owner_id == user.id).order_by(Category.created_at.asc()).all()
    )

    records = (
        db.query(Record)
        .filter(Record.owner_id == user.id, Record.is_deleted.is_(False))
        .order_by(Record.date.asc())
        .all()
    )

    per_category: dict[int, dict[date, Record]] = {}
    for r in records:
        per_category.setdefault(r.category_id, {})[r.date] = r

    abs_series: list[CategorySeries] = []
    rel_series: list[CategorySeries] = []
    cum_series: list[CategorySeries] = []

    # Aggregate maps for the "Все категории" (id=0) line.
    total_by_date: dict[date, Decimal] = {}
    profit_by_date: dict[date, Decimal] = {}

    for cat in categories:
        cat_records = per_category.get(cat.id)
        if not cat_records:
            continue
        # Все даты категории по порядку (не только в периоде): чтобы прибыль для
        # первой записи диапазона считалась по реальному предыдущему балансу,
        # а не от нуля, если до границы периода были более ранние записи.
        all_cat_dates = sorted(cat_records)

        abs_pts: dict[date, Decimal] = {}
        rel_pts: dict[date, Decimal] = {}
        cum_pts: dict[date, Decimal] = {}

        prev_balance = Decimal("0")
        prev_deposit = Decimal("0")
        prev_withdrawal = Decimal("0")
        cumulative = Decimal("0")
        is_first = True

        for d in all_cat_dates:
            rec = cat_records[d]
            balance = Decimal(rec.balance)
            deposit = Decimal(rec.deposit)
            withdrawal = Decimal(rec.withdrawal)

            if is_first:
                # Первая запись категории — это начальный баланс, прибыли не даёт.
                profit = Decimal("0")
                is_first = False
            else:
                profit = balance - prev_balance - (prev_deposit - prev_withdrawal)

            if _in_range(d, resolved_from, resolved_to):
                abs_pts[d] = profit
                rel_pts[d] = profit / balance if balance != 0 else Decimal("0")
                cumulative += profit
                cum_pts[d] = cumulative

            total_by_date[d] = total_by_date.get(d, Decimal("0")) + balance
            profit_by_date[d] = profit_by_date.get(d, Decimal("0")) + profit

            prev_balance = balance
            prev_deposit = deposit
            prev_withdrawal = withdrawal

        if not abs_pts:
            continue

        abs_series.append(
            CategorySeries(
                category_id=cat.id,
                name=cat.name,
                color=cat.color,
                points=[ChartPoint(date=d, value=float(abs_pts[d])) for d in sorted(abs_pts)],
            )
        )
        rel_series.append(
            CategorySeries(
                category_id=cat.id,
                name=cat.name,
                color=cat.color,
                points=[ChartPoint(date=d, value=float(rel_pts[d])) for d in sorted(rel_pts)],
            )
        )
        cum_series.append(
            CategorySeries(
                category_id=cat.id,
                name=cat.name,
                color=cat.color,
                points=[ChartPoint(date=d, value=float(cum_pts[d])) for d in sorted(cum_pts)],
            )
        )

    # "Все категории" (id=0) lines.
    all_dates = sorted(d for d in total_by_date if _in_range(d, resolved_from, resolved_to))
    if all_dates:
        all_abs: dict[date, Decimal] = {}
        all_rel: dict[date, Decimal] = {}
        all_cum: dict[date, Decimal] = {}
        cumulative = Decimal("0")
        for d in all_dates:
            profit = profit_by_date.get(d, Decimal("0"))
            balance = total_by_date.get(d, Decimal("0"))
            all_abs[d] = profit
            all_rel[d] = profit / balance if balance != 0 else Decimal("0")
            cumulative += profit
            all_cum[d] = cumulative

        abs_series.append(
            CategorySeries(
                category_id=ALL_CATEGORIES_ID,
                name=ALL_CATEGORIES_NAME,
                color=ALL_CATEGORIES_COLOR,
                points=[ChartPoint(date=d, value=float(all_abs[d])) for d in all_dates],
            )
        )
        rel_series.append(
            CategorySeries(
                category_id=ALL_CATEGORIES_ID,
                name=ALL_CATEGORIES_NAME,
                color=ALL_CATEGORIES_COLOR,
                points=[ChartPoint(date=d, value=float(all_rel[d])) for d in all_dates],
            )
        )
        cum_series.append(
            CategorySeries(
                category_id=ALL_CATEGORIES_ID,
                name=ALL_CATEGORIES_NAME,
                color=ALL_CATEGORIES_COLOR,
                points=[ChartPoint(date=d, value=float(all_cum[d])) for d in all_dates],
            )
        )

    # Total balance line (flat ChartPoint[]).
    total_points = [
        ChartPoint(date=d, value=float(total_by_date[d]))
        for d in sorted(total_by_date)
        if _in_range(d, resolved_from, resolved_to)
    ]

    return AnalyticsResponse(
        period=Period(preset=preset, from_=resolved_from, to=resolved_to),
        total=total_points,
        profit_absolute=abs_series,
        profit_relative=rel_series,
        cumulative=cum_series,
    )

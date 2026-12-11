import bisect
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


def _interpolate_days(
    start: date, end: date, known: dict[date, Decimal], fill: Decimal = Decimal("0")
) -> list[tuple[date, Decimal]]:
    """Вернуть значения `value(d)` для каждого дня в [start, end]
    в пределах фактического промежутка данных.

    Для дней без фактической записи линейно интерполируем между двумя
    ближайшими известными точками (это заполняет «дыры» и делает линию
    плавной). Дни до первой и после последней известной точки не выводятся,
    чтобы не раздувать диапазон (важно для пресетов вроде `all_time`).
    Если известна одна точка, она используется для всех дней в промежутке.
    """
    known_dates = sorted(known)
    if not known_dates:
        return []

    values = [known[d] for d in known_dates]
    # Ограничиваем диапазон фактическими границами данных, пересечёнными с периодом.
    lo = max(start, known_dates[0])
    hi = min(end, known_dates[-1])
    if lo > hi:
        return []

    if len(known_dates) == 1:
        return [(d, values[0]) for d in _date_range(lo, hi)]

    out: list[tuple[date, Decimal]] = []
    for d in _date_range(lo, hi):
        idx = bisect.bisect_left(known_dates, d)
        if idx < len(known_dates) and known_dates[idx] == d:
            out.append((d, known[d]))
        elif idx == 0:
            out.append((d, values[0]))
        elif idx == len(known_dates):
            out.append((d, values[-1]))
        else:
            d0 = known_dates[idx - 1]
            d1 = known_dates[idx]
            weight = (d - d0).days / (d1 - d0).days
            interp = values[idx - 1] + (values[idx] - values[idx - 1]) * Decimal(str(weight))
            out.append((d, interp))
    return out


def _date_range(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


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
    cum_by_date: dict[date, Decimal] = {}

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
        # Сырые значения баланса категории в периоде (для интерполяции общего графика).
        bal_pts: dict[date, Decimal] = {}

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
                bal_pts[d] = balance

            prev_balance = balance
            prev_deposit = deposit
            prev_withdrawal = withdrawal

        if not abs_pts:
            continue

        # Интерполируем пропущенные дни для каждой метрики категории,
        # чтобы линии были непрерывными (без «дыр») и плавными.
        abs_points = _interpolate_days(resolved_from, resolved_to, abs_pts)
        rel_points = _interpolate_days(resolved_from, resolved_to, rel_pts)
        cum_points = _interpolate_days(resolved_from, resolved_to, cum_pts)
        bal_points = _interpolate_days(resolved_from, resolved_to, bal_pts)

        # В общий баланс и общую прибыль идут ИНТЕРПОЛИРОВАННЫЕ значения
        # по категории, а не только сырые даты с записями. Иначе категория
        # «исчезает» из общего графика в дни, когда у неё нет записи.
        for d, bal in bal_points:
            total_by_date[d] = total_by_date.get(d, Decimal("0")) + bal
        for d, prof in abs_points:
            profit_by_date[d] = profit_by_date.get(d, Decimal("0")) + prof
        # Общая накопительная линия строится как сумма накопительных значений
        # по категориям, а не как бегущая сумма интерполированной прибыли.
        # Сумма интерполированной прибыли не совпадает с суммой накопительных
        # линий категорий (интерполяция потока прибыли не телескопируется).
        for d, cum in cum_points:
            cum_by_date[d] = cum_by_date.get(d, Decimal("0")) + cum

        abs_series.append(
            CategorySeries(
                category_id=cat.id,
                name=cat.name,
                color=cat.color,
                points=[ChartPoint(date=d, value=float(v)) for d, v in abs_points],
            )
        )
        rel_series.append(
            CategorySeries(
                category_id=cat.id,
                name=cat.name,
                color=cat.color,
                points=[ChartPoint(date=d, value=float(v)) for d, v in rel_points],
            )
        )
        cum_series.append(
            CategorySeries(
                category_id=cat.id,
                name=cat.name,
                color=cat.color,
                points=[ChartPoint(date=d, value=float(v)) for d, v in cum_points],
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
            # Общая накопительная прибыль = сумма накопительных значений категорий
            # на эту дату (чтобы overall линия сходилась с суммой линий категорий).
            cumulative = cum_by_date.get(d, Decimal("0"))
            all_cum[d] = cumulative

        # Интерполяция пропущенных дней для линий «Все категории»
        all_abs_points = _interpolate_days(resolved_from, resolved_to, all_abs)
        all_rel_points = _interpolate_days(resolved_from, resolved_to, all_rel)
        all_cum_points = _interpolate_days(resolved_from, resolved_to, all_cum)

        abs_series.append(
            CategorySeries(
                category_id=ALL_CATEGORIES_ID,
                name=ALL_CATEGORIES_NAME,
                color=ALL_CATEGORIES_COLOR,
                points=[ChartPoint(date=d, value=float(v)) for d, v in all_abs_points],
            )
        )
        rel_series.append(
            CategorySeries(
                category_id=ALL_CATEGORIES_ID,
                name=ALL_CATEGORIES_NAME,
                color=ALL_CATEGORIES_COLOR,
                points=[ChartPoint(date=d, value=float(v)) for d, v in all_rel_points],
            )
        )
        cum_series.append(
            CategorySeries(
                category_id=ALL_CATEGORIES_ID,
                name=ALL_CATEGORIES_NAME,
                color=ALL_CATEGORIES_COLOR,
                points=[ChartPoint(date=d, value=float(v)) for d, v in all_cum_points],
            )
        )

    # Total balance line (flat ChartPoint[]).
    total_points = [
        ChartPoint(date=d, value=float(v))
        for d, v in _interpolate_days(resolved_from, resolved_to, total_by_date)
    ]

    return AnalyticsResponse(
        period=Period(preset=preset, from_=resolved_from, to=resolved_to),
        total=total_points,
        profit_absolute=abs_series,
        profit_relative=rel_series,
        cumulative=cum_series,
    )

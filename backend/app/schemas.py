import uuid
from datetime import date as dt_date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator


# --- Users / Admin ---


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    login: str
    created_at: datetime


class AdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    login: str
    created_at: datetime


# --- Auth ---


class RegisterIn(BaseModel):
    login: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=4, max_length=128)


class LoginIn(BaseModel):
    login: str
    password: str


class ChangePasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=4, max_length=128)


class OkResponse(BaseModel):
    ok: bool = True


class RegisterResponse(BaseModel):
    user: UserOut


class LoginResponse(BaseModel):
    user: UserOut


class AdminLoginResponse(BaseModel):
    admin: AdminOut


# --- Categories ---


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    owner_id: str
    is_deleted: bool
    created_at: datetime

    @field_validator("owner_id", mode="before")
    @classmethod
    def _coerce_owner_id(cls, v):
        if isinstance(v, uuid.UUID):
            return str(v)
        return v

    @field_serializer("owner_id")
    @classmethod
    def _serialize_owner_id(cls, v):
        if isinstance(v, uuid.UUID):
            return str(v)
        return v


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    color: Optional[str] = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


# --- Records ---


class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: dt_date
    category_id: int
    balance: Decimal
    deposit: Decimal
    withdrawal: Decimal
    is_deleted: bool
    owner_id: str

    @field_validator("owner_id", mode="before")
    @classmethod
    def _coerce_owner_id(cls, v):
        if isinstance(v, uuid.UUID):
            return str(v)
        return v

    @field_serializer("owner_id")
    @classmethod
    def _serialize_owner_id(cls, v):
        if isinstance(v, uuid.UUID):
            return str(v)
        return v

    @field_serializer("balance", "deposit", "withdrawal")
    @classmethod
    def _serialize_decimal(cls, v):
        if isinstance(v, Decimal):
            return float(v)
        return v


class RecordCreate(BaseModel):
    date: dt_date
    category_id: int
    balance: Decimal = Field(ge=0)
    deposit: Decimal = Field(default=Decimal("0"), ge=0)
    withdrawal: Decimal = Field(default=Decimal("0"), ge=0)


class RecordUpdate(BaseModel):
    date: Optional[dt_date] = None
    category_id: Optional[int] = None
    balance: Optional[Decimal] = Field(default=None, ge=0)
    deposit: Optional[Decimal] = Field(default=None, ge=0)
    withdrawal: Optional[Decimal] = Field(default=None, ge=0)


# --- Analytics ---


class Period(BaseModel):
    preset: Optional[str] = None
    from_: Optional[dt_date] = Field(default=None, alias="from")
    to: Optional[dt_date] = None

    model_config = ConfigDict(populate_by_name=True)


class ChartPoint(BaseModel):
    date: dt_date
    value: float


class CategorySeries(BaseModel):
    category_id: int
    name: str
    color: str
    points: list[ChartPoint]


class AnalyticsResponse(BaseModel):
    period: Period
    total: list[ChartPoint]
    profit_absolute: list[CategorySeries]
    profit_relative: list[CategorySeries]
    cumulative: list[CategorySeries]


# --- Securities ---


class SecurityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    owner_id: str
    created_at: datetime

    @field_validator("owner_id", mode="before")
    @classmethod
    def _coerce_owner_id(cls, v):
        if isinstance(v, uuid.UUID):
            return str(v)
        return v


class SecurityRecordOut(BaseModel):
    id: int
    date: dt_date
    security_id: int
    security_name: str
    quantity: Decimal
    price: Decimal
    owner_id: str

    @field_serializer("quantity", "price")
    @classmethod
    def _serialize_decimal(cls, v):
        if isinstance(v, Decimal):
            return float(v)
        return v


class SecurityRecordCreate(BaseModel):
    date: dt_date
    security_name: str = Field(min_length=1, max_length=255)
    quantity: Decimal = Field(ge=0)
    price: Decimal = Field(ge=0)

    @field_validator("security_name")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("security_name must not be empty")
        return v


class SecurityRecordUpdate(BaseModel):
    date: Optional[dt_date] = None
    security_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    quantity: Optional[Decimal] = Field(default=None, ge=0)
    price: Optional[Decimal] = Field(default=None, ge=0)

    @field_validator("security_name")
    @classmethod
    def _strip_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("security_name must not be empty")
        return v


class SecuritySeries(BaseModel):
    security_id: int
    name: str
    color: str
    points: list[ChartPoint]


class SecuritiesAnalyticsResponse(BaseModel):
    period: Period
    by_security: list[SecuritySeries]
    total: list[ChartPoint]
    flows: list[ChartPoint]
    profit: list[ChartPoint]


class SecuritiesImportResult(BaseModel):
    created: int
    updated: int

"""Mapeo SQLAlchemy del modelo de datos v1. El esquema lo crea Alembic (migraciones a mano)."""

import enum
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, Column, FetchedValue, Date, DateTime, ForeignKey, Integer, MetaData, Numeric, SmallInteger, String, Table
from sqlalchemy.dialects.postgresql import ENUM
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class BankCode(enum.StrEnum):
    BN = "BN"
    BAC = "BAC"


class MovementKind(enum.StrEnum):
    INCOME = "income"
    EXPENSE = "expense"


class TransferDirection(enum.StrEnum):
    TO_SAVINGS = "to_savings"
    FROM_SAVINGS = "from_savings"


class GoalStatus(enum.StrEnum):
    ACTIVE = "active"
    CLOSED = "closed"


def _pg_enum(py_enum: type[enum.Enum], name: str) -> ENUM:
    return ENUM(py_enum, name=name, create_type=False, values_callable=lambda e: [m.value for m in e])


bank_code_enum = _pg_enum(BankCode, "bank_code")
movement_kind_enum = _pg_enum(MovementKind, "movement_kind")
transfer_direction_enum = _pg_enum(TransferDirection, "transfer_direction")
goal_status_enum = _pg_enum(GoalStatus, "goal_status")

MONEY = Numeric(14, 2, asdecimal=True)


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=FetchedValue())
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    bank: Mapped[BankCode] = mapped_column(bank_code_enum, nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    initial_balance: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[MovementKind] = mapped_column(movement_kind_enum, nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    sort_order: Mapped[int] = mapped_column(SmallInteger, nullable=False)


class Movement(Base):
    __tablename__ = "movements"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=FetchedValue())
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    kind: Mapped[MovementKind] = mapped_column(movement_kind_enum, nullable=False)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    category_id: Mapped[int] = mapped_column(Integer, ForeignKey("categories.id"), nullable=False)
    description: Mapped[str | None] = mapped_column(String(120), nullable=True)
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())


class Envelope(Base):
    __tablename__ = "envelopes"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=FetchedValue())
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=FetchedValue())
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[GoalStatus] = mapped_column(goal_status_enum, nullable=False, server_default=FetchedValue())
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())


class Transfer(Base):
    __tablename__ = "transfers"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=FetchedValue())
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    envelope_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("envelopes.id"), nullable=True)
    goal_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("goals.id"), nullable=True)
    direction: Mapped[TransferDirection] = mapped_column(transfer_direction_enum, nullable=False)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False)
    closes_goal: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=FetchedValue())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())


class AccountTransfer(Base):
    """Transferencia entre cuentas BN <-> BAC (v1.1, D-44). No se edita."""

    __tablename__ = "account_transfers"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, server_default=FetchedValue())
    user_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    from_account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    to_account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    description: Mapped[str | None] = mapped_column(String(120), nullable=True)
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=FetchedValue())


# Vistas de saldos (solo lectura). Metadata aparte para que nunca se traten como tablas.
views_metadata = MetaData()

v_account_balances = Table(
    "v_account_balances",
    views_metadata,
    Column("id", PG_UUID(as_uuid=True), primary_key=True),
    Column("user_id", PG_UUID(as_uuid=True)),
    Column("bank", bank_code_enum),
    Column("name", String(60)),
    Column("initial_balance", MONEY),
    Column("created_at", DateTime(timezone=True)),
    Column("balance", MONEY),
)

v_envelope_balances = Table(
    "v_envelope_balances",
    views_metadata,
    Column("id", PG_UUID(as_uuid=True), primary_key=True),
    Column("user_id", PG_UUID(as_uuid=True)),
    Column("account_id", PG_UUID(as_uuid=True)),
    Column("name", String(60)),
    Column("deleted_at", DateTime(timezone=True)),
    Column("created_at", DateTime(timezone=True)),
    Column("balance", MONEY),
)

v_goal_balances = Table(
    "v_goal_balances",
    views_metadata,
    Column("id", PG_UUID(as_uuid=True), primary_key=True),
    Column("user_id", PG_UUID(as_uuid=True)),
    Column("account_id", PG_UUID(as_uuid=True)),
    Column("name", String(60)),
    Column("target_date", Date),
    Column("status", goal_status_enum),
    Column("closed_at", DateTime(timezone=True)),
    Column("deleted_at", DateTime(timezone=True)),
    Column("created_at", DateTime(timezone=True)),
    Column("balance", MONEY),
)

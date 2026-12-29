from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import case, exists, func, or_, select
from sqlalchemy.orm import Session

from app.domain.balances import ZERO
from app.models import Account, AccountTransfer, BankCode, Envelope, Goal, Movement, MovementKind, v_account_balances


def get(session: Session, user_id: UUID, account_id: UUID, *, lock: bool = False) -> Account | None:
    stmt = select(Account).where(Account.id == account_id, Account.user_id == user_id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return session.scalars(stmt).one_or_none()


def get_by_bank(session: Session, user_id: UUID, bank: BankCode, *, lock: bool = False) -> Account | None:
    stmt = select(Account).where(Account.user_id == user_id, Account.bank == bank)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return session.scalars(stmt).one_or_none()


def list_all(session: Session, user_id: UUID) -> list[Account]:
    stmt = select(Account).where(Account.user_id == user_id).order_by(Account.created_at, Account.id)
    return list(session.scalars(stmt))


def balances(session: Session, user_id: UUID) -> dict[UUID, Decimal]:
    v = v_account_balances
    rows = session.execute(select(v.c.id, v.c.balance).where(v.c.user_id == user_id))
    return {row.id: row.balance for row in rows}


def balance(session: Session, user_id: UUID, account_id: UUID) -> Decimal:
    v = v_account_balances
    value = session.scalar(select(v.c.balance).where(v.c.id == account_id, v.c.user_id == user_id))
    return value if value is not None else ZERO


def month_totals(session: Session, user_id: UUID, start: date, end: date) -> dict[UUID, tuple[Decimal, Decimal]]:
    """Ingresos y gastos del mes por cuenta (sin transferencias, C-02)."""
    income = func.coalesce(func.sum(case((Movement.kind == MovementKind.INCOME, Movement.amount))), ZERO)
    expense = func.coalesce(func.sum(case((Movement.kind == MovementKind.EXPENSE, Movement.amount))), ZERO)
    stmt = (
        select(Movement.account_id, income.label("income"), expense.label("expense"))
        .where(Movement.user_id == user_id, Movement.occurred_on.between(start, end))
        .group_by(Movement.account_id)
    )
    return {row.account_id: (row.income, row.expense) for row in session.execute(stmt)}


def has_movements(session: Session, user_id: UUID, account_id: UUID) -> bool:
    stmt = select(exists().where(Movement.account_id == account_id, Movement.user_id == user_id))
    return bool(session.scalar(stmt))


def has_account_transfers(session: Session, user_id: UUID, account_id: UUID) -> bool:
    """RN-43 (v1.1): la cuenta aparece como origen o destino de una transferencia entre cuentas."""
    stmt = select(
        exists().where(
            AccountTransfer.user_id == user_id,
            or_(AccountTransfer.from_account_id == account_id, AccountTransfer.to_account_id == account_id),
        )
    )
    return bool(session.scalar(stmt))


def has_savings(session: Session, user_id: UUID, account_id: UUID) -> bool:
    """Incluye sobres eliminados y objetivos cerrados: conservan historial (RN-47)."""
    envelopes = select(exists().where(Envelope.account_id == account_id, Envelope.user_id == user_id))
    goals = select(exists().where(Goal.account_id == account_id, Goal.user_id == user_id))
    return bool(session.scalar(envelopes)) or bool(session.scalar(goals))

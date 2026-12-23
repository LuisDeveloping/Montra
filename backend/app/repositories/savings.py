from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.engine import Row
from sqlalchemy.orm import Session

from app.domain.balances import ZERO
from app.models import Envelope, Goal, GoalStatus, Transfer, v_envelope_balances, v_goal_balances


# --- Sobres -----------------------------------------------------------------
def get_envelope(session: Session, user_id: UUID, envelope_id: UUID, *, include_deleted: bool = False) -> Envelope | None:
    stmt = select(Envelope).where(Envelope.id == envelope_id, Envelope.user_id == user_id)
    if not include_deleted:
        stmt = stmt.where(Envelope.deleted_at.is_(None))
    return session.scalars(stmt).one_or_none()


def envelope_balance(session: Session, user_id: UUID, envelope_id: UUID) -> Decimal:
    v = v_envelope_balances
    value = session.scalar(select(v.c.balance).where(v.c.id == envelope_id, v.c.user_id == user_id))
    return value if value is not None else ZERO


def active_envelopes(session: Session, user_id: UUID, account_id: UUID | None = None) -> list[Row]:
    v = v_envelope_balances
    stmt = select(v).where(v.c.user_id == user_id, v.c.deleted_at.is_(None))
    if account_id is not None:
        stmt = stmt.where(v.c.account_id == account_id)
    return list(session.execute(stmt.order_by(v.c.created_at, v.c.id)))


def envelope_name_taken(
    session: Session, user_id: UUID, account_id: UUID, name: str, exclude_id: UUID | None = None
) -> bool:
    stmt = select(Envelope.id).where(
        Envelope.user_id == user_id,
        Envelope.account_id == account_id,
        Envelope.deleted_at.is_(None),
        func.lower(Envelope.name) == name.lower(),
    )
    if exclude_id is not None:
        stmt = stmt.where(Envelope.id != exclude_id)
    return session.scalar(stmt.limit(1)) is not None


# --- Objetivos --------------------------------------------------------------
def get_goal(session: Session, user_id: UUID, goal_id: UUID, *, include_deleted: bool = False) -> Goal | None:
    stmt = select(Goal).where(Goal.id == goal_id, Goal.user_id == user_id)
    if not include_deleted:
        stmt = stmt.where(Goal.deleted_at.is_(None))
    return session.scalars(stmt).one_or_none()


def goal_balance(session: Session, user_id: UUID, goal_id: UUID) -> Decimal:
    v = v_goal_balances
    value = session.scalar(select(v.c.balance).where(v.c.id == goal_id, v.c.user_id == user_id))
    return value if value is not None else ZERO


def goals_by_status(session: Session, user_id: UUID, account_id: UUID, status: GoalStatus) -> list[Row]:
    v = v_goal_balances
    stmt = select(v).where(
        v.c.user_id == user_id, v.c.account_id == account_id, v.c.status == status, v.c.deleted_at.is_(None)
    )
    order = (v.c.closed_at.desc(), v.c.id) if status == GoalStatus.CLOSED else (v.c.created_at, v.c.id)
    return list(session.execute(stmt.order_by(*order)))


def goal_name_taken(session: Session, user_id: UUID, account_id: UUID, name: str, exclude_id: UUID | None = None) -> bool:
    stmt = select(Goal.id).where(
        Goal.user_id == user_id,
        Goal.account_id == account_id,
        Goal.deleted_at.is_(None),
        func.lower(Goal.name) == name.lower(),
    )
    if exclude_id is not None:
        stmt = stmt.where(Goal.id != exclude_id)
    return session.scalar(stmt.limit(1)) is not None


# --- Transferencias ---------------------------------------------------------
def get_transfer(session: Session, user_id: UUID, transfer_id: UUID) -> Transfer | None:
    stmt = select(Transfer).where(Transfer.id == transfer_id, Transfer.user_id == user_id)
    return session.scalars(stmt).one_or_none()

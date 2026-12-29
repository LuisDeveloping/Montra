from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Integer, String, Text, and_, case, cast, func, literal, null, or_, select, union_all
from sqlalchemy.orm import Session, aliased

from app.domain.balances import ZERO
from app.models import Account, AccountTransfer, BankCode, Category, Envelope, Goal, Movement, MovementKind, Transfer


def get(session: Session, user_id: UUID, movement_id: UUID, *, lock: bool = False) -> Movement | None:
    stmt = select(Movement).where(Movement.id == movement_id, Movement.user_id == user_id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return session.scalars(stmt).one_or_none()


def month_totals(session: Session, user_id: UUID, start: date, end: date) -> tuple[Decimal, Decimal]:
    income = func.coalesce(func.sum(case((Movement.kind == MovementKind.INCOME, Movement.amount))), ZERO)
    expense = func.coalesce(func.sum(case((Movement.kind == MovementKind.EXPENSE, Movement.amount))), ZERO)
    row = session.execute(
        select(income.label("income"), expense.label("expense")).where(
            Movement.user_id == user_id, Movement.occurred_on.between(start, end)
        )
    ).one()
    return row.income, row.expense


@dataclass(frozen=True)
class HistoryRow:
    id: UUID
    type: str
    account_id: UUID
    bank: BankCode
    account_name: str
    amount: Decimal
    category_id: int | None
    category_name: str | None
    description: str | None
    occurred_on: date
    direction: str | None
    target_kind: str | None
    target_id: UUID | None
    target_name: str | None
    closes_goal: bool
    to_account_id: UUID | None = None
    to_bank: BankCode | None = None
    to_account_name: str | None = None


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def history(
    session: Session,
    user_id: UUID,
    *,
    type_: str,
    bank: BankCode | None,
    q: str | None,
    limit: int,
    offset: int,
) -> tuple[list[HistoryRow], int]:
    """Historial unificado de movimientos y transferencias (RF-20 a RF-22, RF-25, RF-62)."""
    no_to_account = (
        cast(null(), Account.id.type).label("to_account_id"),
        cast(null(), Account.bank.type).label("to_bank"),
        cast(null(), String).label("to_account_name"),
    )
    m_filters = [Movement.user_id == user_id]
    if type_ in ("income", "expense"):
        m_filters.append(Movement.kind == MovementKind(type_))
    if bank is not None:
        m_filters.append(Account.bank == bank)
    if q:
        pattern = f"%{_escape_like(q)}%"
        m_filters.append(
            or_(Movement.description.ilike(pattern, escape="\\"), Category.name.ilike(pattern, escape="\\"))
        )

    movements_q = (
        select(
            Movement.id.label("id"),
            cast(Movement.kind, Text).label("type"),
            Account.id.label("account_id"),
            Account.bank.label("bank"),
            Account.name.label("account_name"),
            Movement.amount.label("amount"),
            Category.id.label("category_id"),
            Category.name.label("category_name"),
            Movement.description.label("description"),
            Movement.occurred_on.label("occurred_on"),
            Movement.created_at.label("created_at"),
            cast(null(), Text).label("direction"),
            cast(null(), Text).label("target_kind"),
            cast(null(), Movement.id.type).label("target_id"),
            cast(null(), String).label("target_name"),
            literal(False).label("closes_goal"),
            *no_to_account,
        )
        .join(Account, Account.id == Movement.account_id)
        .join(Category, Category.id == Movement.category_id)
        .where(and_(*m_filters))
    )

    parts = [movements_q]

    # Las transferencias solo aparecen en "Todos" y la búsqueda no las alcanza.
    if type_ == "all" and not q:
        t_filters = [Transfer.user_id == user_id]
        if bank is not None:
            t_filters.append(Account.bank == bank)
        transfers_q = (
            select(
                Transfer.id.label("id"),
                literal("transfer", Text).label("type"),
                Account.id.label("account_id"),
                Account.bank.label("bank"),
                Account.name.label("account_name"),
                Transfer.amount.label("amount"),
                cast(null(), Integer).label("category_id"),
                cast(null(), String).label("category_name"),
                cast(null(), String).label("description"),
                Transfer.occurred_on.label("occurred_on"),
                Transfer.created_at.label("created_at"),
                cast(Transfer.direction, Text).label("direction"),
                case((Transfer.envelope_id.is_not(None), literal("envelope", Text)), else_=literal("goal", Text)).label(
                    "target_kind"
                ),
                func.coalesce(Envelope.id, Goal.id).label("target_id"),
                func.coalesce(Envelope.name, Goal.name).label("target_name"),
                Transfer.closes_goal.label("closes_goal"),
                *no_to_account,
            )
            .outerjoin(Envelope, Envelope.id == Transfer.envelope_id)
            .outerjoin(Goal, Goal.id == Transfer.goal_id)
            .join(Account, Account.id == func.coalesce(Envelope.account_id, Goal.account_id))
            .where(and_(*t_filters))
        )
        parts.append(transfers_q)

    # Transferencias entre cuentas (v1.1): solo en "Todos"; la búsqueda alcanza su descripción
    # y el filtro por banco las incluye si el origen o el destino es de ese banco.
    if type_ == "all":
        to_account = aliased(Account)
        at_filters = [AccountTransfer.user_id == user_id]
        if bank is not None:
            at_filters.append(or_(Account.bank == bank, to_account.bank == bank))
        if q:
            at_filters.append(AccountTransfer.description.ilike(f"%{_escape_like(q)}%", escape="\\"))
        account_transfers_q = (
            select(
                AccountTransfer.id.label("id"),
                literal("account_transfer", Text).label("type"),
                Account.id.label("account_id"),
                Account.bank.label("bank"),
                Account.name.label("account_name"),
                AccountTransfer.amount.label("amount"),
                cast(null(), Integer).label("category_id"),
                cast(null(), String).label("category_name"),
                AccountTransfer.description.label("description"),
                AccountTransfer.occurred_on.label("occurred_on"),
                AccountTransfer.created_at.label("created_at"),
                cast(null(), Text).label("direction"),
                cast(null(), Text).label("target_kind"),
                cast(null(), Movement.id.type).label("target_id"),
                cast(null(), String).label("target_name"),
                literal(False).label("closes_goal"),
                to_account.id.label("to_account_id"),
                to_account.bank.label("to_bank"),
                to_account.name.label("to_account_name"),
            )
            .join(Account, Account.id == AccountTransfer.from_account_id)
            .join(to_account, to_account.id == AccountTransfer.to_account_id)
            .where(and_(*at_filters))
        )
        parts.append(account_transfers_q)

    combined = union_all(*parts).subquery() if len(parts) > 1 else parts[0].subquery()

    total = session.scalar(select(func.count()).select_from(combined)) or 0
    rows = session.execute(
        select(combined)
        .order_by(combined.c.occurred_on.desc(), combined.c.created_at.desc(), combined.c.id.desc())
        .limit(limit)
        .offset(offset)
    )
    items = [
        HistoryRow(
            id=r.id,
            type=r.type,
            account_id=r.account_id,
            bank=r.bank,
            account_name=r.account_name,
            amount=r.amount,
            category_id=r.category_id,
            category_name=r.category_name,
            description=r.description,
            occurred_on=r.occurred_on,
            direction=r.direction,
            target_kind=r.target_kind,
            target_id=r.target_id,
            target_name=r.target_name,
            closes_goal=r.closes_goal,
            to_account_id=r.to_account_id,
            to_bank=r.to_bank,
            to_account_name=r.to_account_name,
        )
        for r in rows
    ]
    return items, total

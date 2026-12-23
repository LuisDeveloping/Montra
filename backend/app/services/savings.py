"""Ahorros: sobres del BN, objetivos del BAC y transferencias internas (RF-40 a RF-50)."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dates import today_cr
from app.domain import rules
from app.domain.balances import ZERO, bank_total
from app.errors import BusinessRuleError, NotFoundError
from app.models import Account, BankCode, Envelope, Goal, GoalStatus, Transfer, TransferDirection
from app.repositories import accounts as accounts_repo
from app.repositories import savings as repo
from app.schemas.savings import (
    DepositIn,
    EnvelopeCreate,
    EnvelopeOut,
    EnvelopeUpdate,
    GoalCreate,
    GoalGroups,
    GoalOut,
    GoalUpdate,
    SavingsAccount,
    SavingsBAC,
    SavingsBN,
    TransferOut,
    WithdrawAllIn,
)


def _require_bank_account(session: Session, user_id: UUID, bank: BankCode, *, lock: bool = False) -> Account:
    account = accounts_repo.get_by_bank(session, user_id, bank, lock=lock)
    if account is None:
        raise BusinessRuleError("bank_account_missing")
    return account


def _lock_account(session: Session, user_id: UUID, account_id: UUID) -> Account:
    account = accounts_repo.get(session, user_id, account_id, lock=True)
    if account is None:
        raise NotFoundError()
    return account


def _flush_unique_name(session: Session) -> None:
    """Traduce la violación del índice único parcial de nombres a duplicate_name."""
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError as exc:
        raise BusinessRuleError("duplicate_name") from exc


def _transfer_out(transfer: Transfer) -> TransferOut:
    return TransferOut.model_validate(transfer)


def _new_transfer(
    session: Session,
    user_id: UUID,
    *,
    direction: TransferDirection,
    amount: Decimal,
    occurred_on: object,
    envelope_id: UUID | None = None,
    goal_id: UUID | None = None,
    closes_goal: bool = False,
) -> Transfer:
    transfer = Transfer(
        user_id=user_id,
        envelope_id=envelope_id,
        goal_id=goal_id,
        direction=direction,
        amount=amount,
        occurred_on=occurred_on or today_cr(),
        closes_goal=closes_goal,
    )
    session.add(transfer)
    session.flush()
    session.refresh(transfer)
    return transfer


# --- Vistas por banco ---------------------------------------------------------
def savings_bn(session: Session, user_id: UUID) -> SavingsBN:
    account = accounts_repo.get_by_bank(session, user_id, BankCode.BN)
    if account is None:
        return SavingsBN(account=None, envelopes=[], total=ZERO)
    balance = accounts_repo.balance(session, user_id, account.id)
    envelopes = [
        EnvelopeOut(id=r.id, name=r.name, balance=r.balance)
        for r in repo.active_envelopes(session, user_id, account.id)
    ]
    return SavingsBN(
        account=SavingsAccount(id=account.id, name=account.name, balance=balance),
        envelopes=envelopes,
        total=bank_total(balance, (e.balance for e in envelopes)),
    )


def _goal_out_from_row(r: object) -> GoalOut:
    return GoalOut(
        id=r.id,  # type: ignore[attr-defined]
        name=r.name,  # type: ignore[attr-defined]
        target_date=r.target_date,  # type: ignore[attr-defined]
        status=r.status,  # type: ignore[attr-defined]
        closed_at=r.closed_at,  # type: ignore[attr-defined]
        balance=r.balance,  # type: ignore[attr-defined]
    )


def savings_bac(session: Session, user_id: UUID) -> SavingsBAC:
    account = accounts_repo.get_by_bank(session, user_id, BankCode.BAC)
    if account is None:
        return SavingsBAC(account=None, goals=GoalGroups(active=[], closed=[]), total=ZERO)
    balance = accounts_repo.balance(session, user_id, account.id)
    active = [_goal_out_from_row(r) for r in repo.goals_by_status(session, user_id, account.id, GoalStatus.ACTIVE)]
    closed = [_goal_out_from_row(r) for r in repo.goals_by_status(session, user_id, account.id, GoalStatus.CLOSED)]
    return SavingsBAC(
        account=SavingsAccount(id=account.id, name=account.name, balance=balance),
        goals=GoalGroups(active=active, closed=closed),
        total=bank_total(balance, (g.balance for g in active)),
    )


# --- Sobres ---------------------------------------------------------------------
def create_envelope(session: Session, user_id: UUID, data: EnvelopeCreate) -> EnvelopeOut:
    account = _require_bank_account(session, user_id, BankCode.BN)
    if repo.envelope_name_taken(session, user_id, account.id, data.name):
        raise BusinessRuleError("duplicate_name")
    envelope = Envelope(user_id=user_id, account_id=account.id, name=data.name)
    session.add(envelope)
    _flush_unique_name(session)
    return EnvelopeOut(id=envelope.id, name=envelope.name, balance=ZERO)


def rename_envelope(session: Session, user_id: UUID, envelope_id: UUID, data: EnvelopeUpdate) -> EnvelopeOut:
    envelope = repo.get_envelope(session, user_id, envelope_id)
    if envelope is None:
        raise NotFoundError()
    if repo.envelope_name_taken(session, user_id, envelope.account_id, data.name, exclude_id=envelope.id):
        raise BusinessRuleError("duplicate_name")
    envelope.name = data.name
    _flush_unique_name(session)
    return EnvelopeOut(id=envelope.id, name=envelope.name, balance=repo.envelope_balance(session, user_id, envelope.id))


def delete_envelope(session: Session, user_id: UUID, envelope_id: UUID) -> None:
    envelope = repo.get_envelope(session, user_id, envelope_id)
    if envelope is None:
        raise NotFoundError()
    _lock_account(session, user_id, envelope.account_id)
    rules.check_envelope_delete(repo.envelope_balance(session, user_id, envelope.id))
    envelope.deleted_at = datetime.now(UTC)
    session.flush()


def deposit_envelope(session: Session, user_id: UUID, envelope_id: UUID, data: DepositIn) -> TransferOut:
    """RF-43, RN-20, RN-21: sale de la cuenta BN y entra al sobre."""
    envelope = repo.get_envelope(session, user_id, envelope_id)
    if envelope is None:
        raise NotFoundError()
    _lock_account(session, user_id, envelope.account_id)
    rules.ensure_sufficient(accounts_repo.balance(session, user_id, envelope.account_id), data.amount)
    transfer = _new_transfer(
        session,
        user_id,
        direction=TransferDirection.TO_SAVINGS,
        amount=data.amount,
        occurred_on=data.occurred_on,
        envelope_id=envelope.id,
    )
    return _transfer_out(transfer)


def withdraw_envelope(session: Session, user_id: UUID, envelope_id: UUID, data: DepositIn) -> TransferOut:
    """RF-43, RN-20, RN-21: sale del sobre y vuelve a la cuenta BN."""
    envelope = repo.get_envelope(session, user_id, envelope_id)
    if envelope is None:
        raise NotFoundError()
    _lock_account(session, user_id, envelope.account_id)
    rules.ensure_sufficient(repo.envelope_balance(session, user_id, envelope.id), data.amount)
    transfer = _new_transfer(
        session,
        user_id,
        direction=TransferDirection.FROM_SAVINGS,
        amount=data.amount,
        occurred_on=data.occurred_on,
        envelope_id=envelope.id,
    )
    return _transfer_out(transfer)


# --- Objetivos --------------------------------------------------------------------
def _goal_out(session: Session, user_id: UUID, goal: Goal) -> GoalOut:
    return GoalOut(
        id=goal.id,
        name=goal.name,
        target_date=goal.target_date,
        status=goal.status,
        closed_at=goal.closed_at,
        balance=repo.goal_balance(session, user_id, goal.id),
    )


def create_goal(session: Session, user_id: UUID, data: GoalCreate) -> GoalOut:
    account = _require_bank_account(session, user_id, BankCode.BAC)
    if repo.goal_name_taken(session, user_id, account.id, data.name):
        raise BusinessRuleError("duplicate_name")
    goal = Goal(user_id=user_id, account_id=account.id, name=data.name, target_date=data.target_date)
    session.add(goal)
    _flush_unique_name(session)
    session.refresh(goal)
    return _goal_out(session, user_id, goal)


def update_goal(session: Session, user_id: UUID, goal_id: UUID, data: GoalUpdate) -> GoalOut:
    goal = repo.get_goal(session, user_id, goal_id)
    if goal is None:
        raise NotFoundError()
    rules.check_goal_open(goal.status)
    fields = data.model_fields_set
    if "name" in fields and data.name is not None:
        if repo.goal_name_taken(session, user_id, goal.account_id, data.name, exclude_id=goal.id):
            raise BusinessRuleError("duplicate_name")
        goal.name = data.name
    if "target_date" in fields:
        goal.target_date = data.target_date
    _flush_unique_name(session)
    session.refresh(goal)
    return _goal_out(session, user_id, goal)


def delete_goal(session: Session, user_id: UUID, goal_id: UUID) -> None:
    goal = repo.get_goal(session, user_id, goal_id)
    if goal is None:
        raise NotFoundError()
    _lock_account(session, user_id, goal.account_id)
    rules.check_goal_delete(goal.status, repo.goal_balance(session, user_id, goal.id))
    goal.deleted_at = datetime.now(UTC)
    session.flush()


def deposit_goal(session: Session, user_id: UUID, goal_id: UUID, data: DepositIn) -> TransferOut:
    """RF-46, RN-30, RN-33: sale de la Planilla y entra al objetivo."""
    goal = repo.get_goal(session, user_id, goal_id)
    if goal is None:
        raise NotFoundError()
    _lock_account(session, user_id, goal.account_id)
    session.refresh(goal)
    rules.check_goal_open(goal.status)
    rules.ensure_sufficient(accounts_repo.balance(session, user_id, goal.account_id), data.amount)
    transfer = _new_transfer(
        session,
        user_id,
        direction=TransferDirection.TO_SAVINGS,
        amount=data.amount,
        occurred_on=data.occurred_on,
        goal_id=goal.id,
    )
    return _transfer_out(transfer)


def withdraw_all_goal(session: Session, user_id: UUID, goal_id: UUID, data: WithdrawAllIn) -> TransferOut:
    """RF-47, RN-31, RN-32, RN-35: retiro total hacia la Planilla y cierre del objetivo."""
    goal = repo.get_goal(session, user_id, goal_id)
    if goal is None:
        raise NotFoundError()
    _lock_account(session, user_id, goal.account_id)
    session.refresh(goal)
    balance = repo.goal_balance(session, user_id, goal.id)
    rules.check_goal_withdraw_all(goal.status, balance)
    transfer = _new_transfer(
        session,
        user_id,
        direction=TransferDirection.FROM_SAVINGS,
        amount=balance,
        occurred_on=data.occurred_on,
        goal_id=goal.id,
        closes_goal=True,
    )
    goal.status = GoalStatus.CLOSED
    goal.closed_at = datetime.now(UTC)
    session.flush()
    return _transfer_out(transfer)


# --- Transferencias -----------------------------------------------------------------
def delete_transfer(session: Session, user_id: UUID, transfer_id: UUID) -> None:
    """RF-27: una transferencia no se edita; se elimina con las mismas validaciones de saldo."""
    transfer = repo.get_transfer(session, user_id, transfer_id)
    if transfer is None:
        raise NotFoundError()

    if transfer.envelope_id is not None:
        envelope = repo.get_envelope(session, user_id, transfer.envelope_id, include_deleted=True)
        if envelope is None:
            raise NotFoundError()
        account_id, deleted = envelope.account_id, envelope.deleted_at is not None
        _lock_account(session, user_id, account_id)
        savings_balance = repo.envelope_balance(session, user_id, envelope.id)
    else:
        assert transfer.goal_id is not None
        goal = repo.get_goal(session, user_id, transfer.goal_id, include_deleted=True)
        if goal is None:
            raise NotFoundError()
        account_id, deleted = goal.account_id, goal.deleted_at is not None
        _lock_account(session, user_id, account_id)
        savings_balance = repo.goal_balance(session, user_id, goal.id)

    rules.check_transfer_delete(
        direction=transfer.direction,
        amount=transfer.amount,
        closes_goal=transfer.closes_goal,
        savings_deleted=deleted,
        account_balance=accounts_repo.balance(session, user_id, account_id),
        savings_balance=savings_balance,
    )
    session.delete(transfer)
    session.flush()

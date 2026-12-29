"""Transferencias entre cuentas BN <-> BAC (v1.1, D-44: RF-60 a RF-63, RN-60 a RN-64)."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.dates import today_cr
from app.domain import rules
from app.errors import NotFoundError
from app.models import AccountTransfer
from app.repositories import account_transfers as repo
from app.repositories import accounts as accounts_repo
from app.schemas.account_transfers import AccountTransferCreate, AccountTransferOut


def _lock_accounts(session: Session, user_id: UUID, account_ids: set[UUID]) -> None:
    """Bloquea las cuentas en orden fijo para evitar interbloqueos."""
    for account_id in sorted(account_ids, key=str):
        if accounts_repo.get(session, user_id, account_id, lock=True) is None:
            raise NotFoundError()


def create_account_transfer(session: Session, user_id: UUID, data: AccountTransferCreate) -> AccountTransferOut:
    _lock_accounts(session, user_id, {data.from_account_id, data.to_account_id})
    from_balance = accounts_repo.balance(session, user_id, data.from_account_id)
    rules.check_new_account_transfer(from_balance, data.amount)
    transfer = AccountTransfer(
        user_id=user_id,
        from_account_id=data.from_account_id,
        to_account_id=data.to_account_id,
        amount=data.amount,
        description=data.description,
        occurred_on=data.occurred_on or today_cr(),
    )
    session.add(transfer)
    session.flush()
    session.refresh(transfer)
    return AccountTransferOut.model_validate(transfer)


def delete_account_transfer(session: Session, user_id: UUID, transfer_id: UUID) -> None:
    transfer = repo.get(session, user_id, transfer_id)
    if transfer is None:
        raise NotFoundError()
    _lock_accounts(session, user_id, {transfer.from_account_id, transfer.to_account_id})
    transfer = repo.get(session, user_id, transfer_id, lock=True)
    if transfer is None:
        raise NotFoundError()
    to_balance = accounts_repo.balance(session, user_id, transfer.to_account_id)
    rules.check_account_transfer_delete(to_balance, transfer.amount)
    session.delete(transfer)
    session.flush()

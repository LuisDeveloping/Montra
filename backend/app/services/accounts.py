from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dates import month_bounds, today_cr
from app.domain import rules
from app.domain.balances import ZERO
from app.errors import BusinessRuleError, NotFoundError
from app.models import Account
from app.repositories import accounts as repo
from app.schemas.accounts import AccountCreate, AccountOut, AccountUpdate


def _to_out(session: Session, user_id: UUID, account: Account) -> AccountOut:
    start, end = month_bounds(today_cr())
    income, expense = repo.month_totals(session, user_id, start, end).get(account.id, (ZERO, ZERO))
    return AccountOut(
        id=account.id,
        bank=account.bank,
        name=account.name,
        initial_balance=account.initial_balance,
        balance=repo.balance(session, user_id, account.id),
        month_income=income,
        month_expense=expense,
        created_at=account.created_at,
    )


def list_accounts(session: Session, user_id: UUID) -> list[AccountOut]:
    start, end = month_bounds(today_cr())
    balances = repo.balances(session, user_id)
    totals = repo.month_totals(session, user_id, start, end)
    result = []
    for account in repo.list_all(session, user_id):
        income, expense = totals.get(account.id, (ZERO, ZERO))
        result.append(
            AccountOut(
                id=account.id,
                bank=account.bank,
                name=account.name,
                initial_balance=account.initial_balance,
                balance=balances.get(account.id, ZERO),
                month_income=income,
                month_expense=expense,
                created_at=account.created_at,
            )
        )
    return result


def get_account(session: Session, user_id: UUID, account_id: UUID) -> AccountOut:
    account = repo.get(session, user_id, account_id)
    if account is None:
        raise NotFoundError()
    return _to_out(session, user_id, account)


def create_account(session: Session, user_id: UUID, data: AccountCreate) -> AccountOut:
    if repo.get_by_bank(session, user_id, data.bank) is not None:
        raise BusinessRuleError("duplicate_bank")
    account = Account(user_id=user_id, bank=data.bank, name=data.name, initial_balance=data.initial_balance)
    session.add(account)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError as exc:  # carrera con otra petición (uq_accounts_user_bank)
        raise BusinessRuleError("duplicate_bank") from exc
    session.refresh(account)
    return _to_out(session, user_id, account)


def update_account(session: Session, user_id: UUID, account_id: UUID, data: AccountUpdate) -> AccountOut:
    account = repo.get(session, user_id, account_id, lock=True)
    if account is None:
        raise NotFoundError()
    if "name" in data.model_fields_set and data.name is not None:
        account.name = data.name
    if "initial_balance" in data.model_fields_set and data.initial_balance is not None:
        current = repo.balance(session, user_id, account.id)
        rules.check_initial_balance_change(current, account.initial_balance, data.initial_balance)
        account.initial_balance = data.initial_balance
    session.flush()
    session.refresh(account)
    return _to_out(session, user_id, account)


def delete_account(session: Session, user_id: UUID, account_id: UUID) -> None:
    account = repo.get(session, user_id, account_id, lock=True)
    if account is None:
        raise NotFoundError()
    rules.check_account_delete(
        has_movements=repo.has_movements(session, user_id, account.id),
        has_savings=repo.has_savings(session, user_id, account.id),
        has_account_transfers=repo.has_account_transfers(session, user_id, account.id),
    )
    session.delete(account)
    session.flush()

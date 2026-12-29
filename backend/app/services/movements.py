from uuid import UUID

from sqlalchemy.orm import Session

from app.dates import today_cr
from app.domain import rules
from app.domain.rules import MovementState
from app.errors import FieldValidationError, NotFoundError
from app.models import BankCode, Category, Movement, MovementKind, TransferDirection
from app.repositories import accounts as accounts_repo
from app.repositories import categories as categories_repo
from app.repositories import movements as repo
from app.schemas.movements import (
    AccountRef,
    AccountTransferInfo,
    CategoryRef,
    HistoryItem,
    HistoryPage,
    MovementCreate,
    MovementOut,
    MovementUpdate,
    TransferInfo,
    TransferTarget,
)


def _category_for(session: Session, category_id: int, kind: MovementKind) -> Category:
    category = categories_repo.get(session, category_id)
    if category is None:
        raise FieldValidationError("category_id", "La categoría no existe.")
    if category.kind != kind:
        raise FieldValidationError("category_id", "La categoría no corresponde al tipo de movimiento.")
    return category


def _to_out(movement: Movement, category: Category) -> MovementOut:
    return MovementOut(
        id=movement.id,
        account_id=movement.account_id,
        kind=movement.kind,
        amount=movement.amount,
        category=CategoryRef(id=category.id, name=category.name),
        description=movement.description,
        occurred_on=movement.occurred_on,
        created_at=movement.created_at,
        updated_at=movement.updated_at,
    )


def _lock_accounts(session: Session, user_id: UUID, account_ids: set[UUID]) -> None:
    """Bloquea las cuentas en orden fijo para evitar interbloqueos."""
    for account_id in sorted(account_ids, key=str):
        if accounts_repo.get(session, user_id, account_id, lock=True) is None:
            raise NotFoundError()


def get_movement(session: Session, user_id: UUID, movement_id: UUID) -> MovementOut:
    movement = repo.get(session, user_id, movement_id)
    if movement is None:
        raise NotFoundError()
    category = categories_repo.get(session, movement.category_id)
    assert category is not None
    return _to_out(movement, category)


def create_movement(session: Session, user_id: UUID, data: MovementCreate) -> MovementOut:
    _lock_accounts(session, user_id, {data.account_id})
    category = _category_for(session, data.category_id, data.kind)
    balance = accounts_repo.balance(session, user_id, data.account_id)
    rules.check_new_movement(balance, data.kind, data.amount)
    movement = Movement(
        user_id=user_id,
        account_id=data.account_id,
        kind=data.kind,
        amount=data.amount,
        category_id=category.id,
        description=data.description,
        occurred_on=data.occurred_on or today_cr(),
    )
    session.add(movement)
    session.flush()
    session.refresh(movement)
    return _to_out(movement, category)


def update_movement(session: Session, user_id: UUID, movement_id: UUID, data: MovementUpdate) -> MovementOut:
    movement = repo.get(session, user_id, movement_id)
    if movement is None:
        raise NotFoundError()
    fields = data.model_fields_set
    new_account_id = data.account_id if "account_id" in fields and data.account_id else movement.account_id
    _lock_accounts(session, user_id, {movement.account_id, new_account_id})
    movement = repo.get(session, user_id, movement_id, lock=True)
    if movement is None:
        raise NotFoundError()

    new_kind = data.kind if "kind" in fields and data.kind else movement.kind
    new_amount = data.amount if "amount" in fields and data.amount else movement.amount
    new_category_id = data.category_id if "category_id" in fields and data.category_id else movement.category_id
    category = _category_for(session, new_category_id, new_kind)

    old = MovementState(movement.account_id, movement.kind, movement.amount)
    new = MovementState(new_account_id, new_kind, new_amount)
    balances = {aid: accounts_repo.balance(session, user_id, aid) for aid in {old.account_id, new.account_id}}
    rules.check_movement_update(balances, old, new)

    movement.account_id = new_account_id
    movement.kind = new_kind
    movement.amount = new_amount
    movement.category_id = category.id
    if "description" in fields:
        movement.description = data.description
    if "occurred_on" in fields and data.occurred_on:
        movement.occurred_on = data.occurred_on
    session.flush()
    session.refresh(movement)
    return _to_out(movement, category)


def delete_movement(session: Session, user_id: UUID, movement_id: UUID) -> None:
    movement = repo.get(session, user_id, movement_id)
    if movement is None:
        raise NotFoundError()
    _lock_accounts(session, user_id, {movement.account_id})
    movement = repo.get(session, user_id, movement_id, lock=True)
    if movement is None:
        raise NotFoundError()
    balance = accounts_repo.balance(session, user_id, movement.account_id)
    rules.check_movement_delete(balance, MovementState(movement.account_id, movement.kind, movement.amount))
    session.delete(movement)
    session.flush()


def history(
    session: Session, user_id: UUID, *, type_: str, bank: BankCode | None, q: str | None, limit: int, offset: int
) -> HistoryPage:
    rows, total = repo.history(session, user_id, type_=type_, bank=bank, q=q, limit=limit, offset=offset)
    items = []
    for r in rows:
        transfer = None
        if r.type == "transfer":
            assert r.direction and r.target_kind and r.target_id and r.target_name is not None
            transfer = TransferInfo(
                direction=TransferDirection(r.direction),
                target=TransferTarget(kind=r.target_kind, id=r.target_id, name=r.target_name),  # type: ignore[arg-type]
                closes_goal=r.closes_goal,
            )
        account = AccountRef(id=r.account_id, bank=r.bank, name=r.account_name)
        account_transfer = None
        if r.type == "account_transfer":
            assert r.to_account_id and r.to_bank and r.to_account_name is not None
            account_transfer = AccountTransferInfo(
                from_account=account,
                to_account=AccountRef(id=r.to_account_id, bank=r.to_bank, name=r.to_account_name),
            )
        category = (
            CategoryRef(id=r.category_id, name=r.category_name)
            if r.category_id is not None and r.category_name is not None
            else None
        )
        items.append(
            HistoryItem(
                id=r.id,
                type=r.type,  # type: ignore[arg-type]
                account=account,
                amount=r.amount,
                category=category,
                description=r.description,
                occurred_on=r.occurred_on,
                transfer=transfer,
                account_transfer=account_transfer,
            )
        )
    return HistoryPage(items=items, total=total, limit=limit, offset=offset)

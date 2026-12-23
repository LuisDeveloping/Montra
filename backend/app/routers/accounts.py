from uuid import UUID

from fastapi import APIRouter, Response, status

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.schemas.accounts import AccountCreate, AccountOut, AccountUpdate
from app.services import accounts as service

router = APIRouter(prefix="/accounts", tags=["cuentas"])


@router.get("", response_model=list[AccountOut])
def list_accounts(user: CurrentUserDep, session: SessionDep) -> list[AccountOut]:
    return service.list_accounts(session, user.id)


@router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(data: AccountCreate, user: CurrentUserDep, session: SessionDep) -> AccountOut:
    return service.create_account(session, user.id, data)


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: UUID, user: CurrentUserDep, session: SessionDep) -> AccountOut:
    return service.get_account(session, user.id, account_id)


@router.patch("/{account_id}", response_model=AccountOut)
def update_account(account_id: UUID, data: AccountUpdate, user: CurrentUserDep, session: SessionDep) -> AccountOut:
    return service.update_account(session, user.id, account_id, data)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(account_id: UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    service.delete_account(session, user.id, account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

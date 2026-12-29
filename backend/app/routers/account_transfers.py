from uuid import UUID

from fastapi import APIRouter, Response, status

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.schemas.account_transfers import AccountTransferCreate, AccountTransferOut
from app.services import account_transfers as service

router = APIRouter(prefix="/account-transfers", tags=["transferencias entre cuentas"])


@router.post("", response_model=AccountTransferOut, status_code=status.HTTP_201_CREATED)
def create_account_transfer(data: AccountTransferCreate, user: CurrentUserDep, session: SessionDep) -> AccountTransferOut:
    return service.create_account_transfer(session, user.id, data)


@router.delete("/{transfer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account_transfer(transfer_id: UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    service.delete_account_transfer(session, user.id, transfer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

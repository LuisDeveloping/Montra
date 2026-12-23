from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response, status

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.models import BankCode
from app.schemas.movements import HistoryPage, MovementCreate, MovementOut, MovementUpdate
from app.services import movements as service
from app.services import savings as savings_service

router = APIRouter(tags=["movimientos"])


@router.get("/movements", response_model=HistoryPage)
def list_history(
    user: CurrentUserDep,
    session: SessionDep,
    type: Annotated[Literal["all", "income", "expense"], Query()] = "all",
    bank: Annotated[BankCode | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> HistoryPage:
    search = q.strip() if q else None
    return service.history(session, user.id, type_=type, bank=bank, q=search or None, limit=limit, offset=offset)


@router.post("/movements", response_model=MovementOut, status_code=status.HTTP_201_CREATED)
def create_movement(data: MovementCreate, user: CurrentUserDep, session: SessionDep) -> MovementOut:
    return service.create_movement(session, user.id, data)


@router.get("/movements/{movement_id}", response_model=MovementOut)
def get_movement(movement_id: UUID, user: CurrentUserDep, session: SessionDep) -> MovementOut:
    return service.get_movement(session, user.id, movement_id)


@router.patch("/movements/{movement_id}", response_model=MovementOut)
def update_movement(
    movement_id: UUID, data: MovementUpdate, user: CurrentUserDep, session: SessionDep
) -> MovementOut:
    return service.update_movement(session, user.id, movement_id, data)


@router.delete("/movements/{movement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movement(movement_id: UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    service.delete_movement(session, user.id, movement_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/transfers/{transfer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transfer(transfer_id: UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    savings_service.delete_transfer(session, user.id, transfer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

from uuid import UUID

from fastapi import APIRouter, Response, status

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.schemas.savings import (
    DepositIn,
    EnvelopeCreate,
    EnvelopeOut,
    EnvelopeUpdate,
    GoalCreate,
    GoalOut,
    GoalUpdate,
    SavingsBAC,
    SavingsBN,
    TransferOut,
    WithdrawAllIn,
)
from app.services import savings as service

router = APIRouter(tags=["ahorros"])


@router.get("/savings/bn", response_model=SavingsBN)
def savings_bn(user: CurrentUserDep, session: SessionDep) -> SavingsBN:
    return service.savings_bn(session, user.id)


@router.get("/savings/bac", response_model=SavingsBAC)
def savings_bac(user: CurrentUserDep, session: SessionDep) -> SavingsBAC:
    return service.savings_bac(session, user.id)


# --- Sobres del BN ------------------------------------------------------------
@router.post("/envelopes", response_model=EnvelopeOut, status_code=status.HTTP_201_CREATED)
def create_envelope(data: EnvelopeCreate, user: CurrentUserDep, session: SessionDep) -> EnvelopeOut:
    return service.create_envelope(session, user.id, data)


@router.patch("/envelopes/{envelope_id}", response_model=EnvelopeOut)
def rename_envelope(envelope_id: UUID, data: EnvelopeUpdate, user: CurrentUserDep, session: SessionDep) -> EnvelopeOut:
    return service.rename_envelope(session, user.id, envelope_id, data)


@router.delete("/envelopes/{envelope_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_envelope(envelope_id: UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    service.delete_envelope(session, user.id, envelope_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/envelopes/{envelope_id}/deposit", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
def deposit_envelope(envelope_id: UUID, data: DepositIn, user: CurrentUserDep, session: SessionDep) -> TransferOut:
    return service.deposit_envelope(session, user.id, envelope_id, data)


@router.post("/envelopes/{envelope_id}/withdraw", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
def withdraw_envelope(envelope_id: UUID, data: DepositIn, user: CurrentUserDep, session: SessionDep) -> TransferOut:
    return service.withdraw_envelope(session, user.id, envelope_id, data)


# --- Objetivos del BAC ----------------------------------------------------------
@router.post("/goals", response_model=GoalOut, status_code=status.HTTP_201_CREATED)
def create_goal(data: GoalCreate, user: CurrentUserDep, session: SessionDep) -> GoalOut:
    return service.create_goal(session, user.id, data)


@router.patch("/goals/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: UUID, data: GoalUpdate, user: CurrentUserDep, session: SessionDep) -> GoalOut:
    return service.update_goal(session, user.id, goal_id, data)


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(goal_id: UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    service.delete_goal(session, user.id, goal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/goals/{goal_id}/deposit", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
def deposit_goal(goal_id: UUID, data: DepositIn, user: CurrentUserDep, session: SessionDep) -> TransferOut:
    return service.deposit_goal(session, user.id, goal_id, data)


@router.post("/goals/{goal_id}/withdraw-all", response_model=TransferOut, status_code=status.HTTP_201_CREATED)
def withdraw_all_goal(
    goal_id: UUID, user: CurrentUserDep, session: SessionDep, data: WithdrawAllIn | None = None
) -> TransferOut:
    return service.withdraw_all_goal(session, user.id, goal_id, data or WithdrawAllIn())

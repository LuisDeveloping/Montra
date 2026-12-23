from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, field_validator

from app.models import GoalStatus, TransferDirection
from app.schemas.common import MoneyOut, NameIn, PastOrTodayDate, PositiveMoneyIn, RequestModel, ResponseModel, reject_null


class EnvelopeCreate(RequestModel):
    name: NameIn


class EnvelopeUpdate(RequestModel):
    name: NameIn


class GoalCreate(RequestModel):
    name: NameIn
    target_date: date | None = None


class GoalUpdate(RequestModel):
    name: NameIn | None = None
    target_date: date | None = None  # null la borra

    @field_validator("name")
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        return reject_null(value)


class DepositIn(RequestModel):
    amount: PositiveMoneyIn
    occurred_on: PastOrTodayDate | None = None


class WithdrawAllIn(RequestModel):
    occurred_on: PastOrTodayDate | None = None


class TransferOut(ResponseModel):
    id: UUID
    direction: TransferDirection
    amount: MoneyOut
    occurred_on: date
    closes_goal: bool
    envelope_id: UUID | None
    goal_id: UUID | None
    created_at: datetime


class EnvelopeOut(BaseModel):
    id: UUID
    name: str
    balance: MoneyOut


class GoalOut(BaseModel):
    id: UUID
    name: str
    target_date: date | None
    status: GoalStatus
    closed_at: datetime | None
    balance: MoneyOut


class SavingsAccount(BaseModel):
    id: UUID
    name: str
    balance: MoneyOut


class SavingsBN(BaseModel):
    account: SavingsAccount | None
    envelopes: list[EnvelopeOut]
    total: MoneyOut


class GoalGroups(BaseModel):
    active: list[GoalOut]
    closed: list[GoalOut]


class SavingsBAC(BaseModel):
    account: SavingsAccount | None
    goals: GoalGroups
    total: MoneyOut

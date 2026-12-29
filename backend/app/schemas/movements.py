from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, field_validator

from app.models import BankCode, MovementKind, TransferDirection
from app.schemas.common import (
    DescriptionIn,
    MoneyOut,
    PastOrTodayDate,
    PositiveMoneyIn,
    RequestModel,
    ResponseModel,
    reject_null,
)


class MovementCreate(RequestModel):
    account_id: UUID
    kind: MovementKind
    amount: PositiveMoneyIn
    category_id: int
    description: DescriptionIn = None
    occurred_on: PastOrTodayDate | None = None


class MovementUpdate(RequestModel):
    account_id: UUID | None = None
    kind: MovementKind | None = None
    amount: PositiveMoneyIn | None = None
    category_id: int | None = None
    description: DescriptionIn = None
    occurred_on: PastOrTodayDate | None = None

    @field_validator("account_id", "kind", "amount", "category_id", "occurred_on")
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        return reject_null(value)


class CategoryRef(BaseModel):
    id: int
    name: str


class MovementOut(ResponseModel):
    id: UUID
    account_id: UUID
    kind: MovementKind
    amount: MoneyOut
    category: CategoryRef
    description: str | None
    occurred_on: date
    created_at: datetime
    updated_at: datetime


class AccountRef(BaseModel):
    id: UUID
    bank: BankCode
    name: str


class TransferTarget(BaseModel):
    kind: Literal["envelope", "goal"]
    id: UUID
    name: str


class TransferInfo(BaseModel):
    direction: TransferDirection
    target: TransferTarget
    closes_goal: bool


class AccountTransferInfo(BaseModel):
    from_account: AccountRef
    to_account: AccountRef


class HistoryItem(BaseModel):
    id: UUID
    type: Literal["income", "expense", "transfer", "account_transfer"]
    account: AccountRef
    amount: MoneyOut
    category: CategoryRef | None
    description: str | None
    occurred_on: date
    transfer: TransferInfo | None
    account_transfer: AccountTransferInfo | None = None


class HistoryPage(BaseModel):
    items: list[HistoryItem]
    total: int
    limit: int
    offset: int

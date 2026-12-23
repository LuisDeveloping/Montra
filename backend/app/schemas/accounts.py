from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import field_validator

from app.models import BankCode
from app.schemas.common import MoneyOut, NameIn, NonNegativeMoneyIn, RequestModel, ResponseModel, reject_null


class AccountCreate(RequestModel):
    bank: BankCode
    name: NameIn
    initial_balance: NonNegativeMoneyIn = Decimal("0.00")


class AccountUpdate(RequestModel):
    name: NameIn | None = None
    initial_balance: NonNegativeMoneyIn | None = None

    @field_validator("name", "initial_balance")
    @classmethod
    def _not_null(cls, value: Any) -> Any:
        return reject_null(value)


class AccountOut(ResponseModel):
    id: UUID
    bank: BankCode
    name: str
    initial_balance: MoneyOut
    balance: MoneyOut
    month_income: MoneyOut
    month_expense: MoneyOut
    created_at: datetime

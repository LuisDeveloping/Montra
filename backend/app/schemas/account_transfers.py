from datetime import date, datetime
from typing import Any
from uuid import UUID

from pydantic import ValidationInfo, field_validator

from app.schemas.common import DescriptionIn, MoneyOut, PastOrTodayDate, PositiveMoneyIn, RequestModel, ResponseModel


class AccountTransferCreate(RequestModel):
    from_account_id: UUID
    to_account_id: UUID
    amount: PositiveMoneyIn
    description: DescriptionIn = None
    occurred_on: PastOrTodayDate | None = None

    @field_validator("to_account_id")
    @classmethod
    def _distinct_accounts(cls, value: Any, info: ValidationInfo) -> Any:
        """RN-61: origen y destino deben ser cuentas distintas."""
        if value == info.data.get("from_account_id"):
            raise ValueError("La cuenta de destino debe ser distinta de la de origen.")
        return value


class AccountTransferOut(ResponseModel):
    id: UUID
    from_account_id: UUID
    to_account_id: UUID
    amount: MoneyOut
    description: str | None
    occurred_on: date
    created_at: datetime

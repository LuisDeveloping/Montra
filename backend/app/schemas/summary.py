from pydantic import BaseModel

from app.models import MovementKind
from app.schemas.common import MoneyOut


class MonthMetrics(BaseModel):
    year: int
    month: int
    income: MoneyOut
    expense: MoneyOut
    available_to_save: MoneyOut


class SummaryOut(BaseModel):
    total_balance: MoneyOut
    accounts_count: int
    month: MonthMetrics


class CategoryOut(BaseModel):
    id: int
    kind: MovementKind
    name: str
    sort_order: int

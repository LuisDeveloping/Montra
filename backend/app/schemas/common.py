"""Tipos compartidos: dinero como texto, nombres, descripción y fechas de negocio."""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, PlainSerializer

from app.dates import today_cr

# NUMERIC(14, 2): hasta 12 dígitos enteros y 2 decimales.
_MONEY_RE = re.compile(r"^\d{1,12}(\.\d{1,2})?$")


def _parse_money(value: Any) -> Decimal:
    if not isinstance(value, str):
        raise ValueError("El monto debe enviarse como texto, por ejemplo \"1000.00\".")
    text = value.strip()
    if not _MONEY_RE.match(text):
        raise ValueError("Monto inválido: usa punto decimal y hasta 2 decimales.")
    return Decimal(text).quantize(Decimal("0.01"))


def _parse_positive_money(value: Any) -> Decimal:
    amount = _parse_money(value)
    if amount <= 0:
        raise ValueError("El monto debe ser mayor que cero.")
    return amount


def _serialize_money(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01')):f}"


def _parse_name(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("El nombre debe ser texto.")
    text = value.strip()
    if not 1 <= len(text) <= 60:
        raise ValueError("El nombre debe tener entre 1 y 60 caracteres.")
    return text


def _parse_description(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("La descripción debe ser texto.")
    text = value.strip()
    if not text:
        return None
    if len(text) > 120:
        raise ValueError("La descripción admite máximo 120 caracteres.")
    return text


def _parse_past_or_today(value: Any) -> date:
    if isinstance(value, date):
        day = value
    elif isinstance(value, str):
        try:
            day = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Fecha inválida: usa el formato AAAA-MM-DD.") from exc
    else:
        raise ValueError("Fecha inválida: usa el formato AAAA-MM-DD.")
    if day > today_cr():
        raise ValueError("La fecha no puede ser futura.")
    return day


def reject_null(value: Any) -> Any:
    """En PATCH, un campo no anulable puede omitirse pero no enviarse como null."""
    if value is None:
        raise ValueError("Este campo no puede ser null.")
    return value


MoneyOut = Annotated[Decimal, PlainSerializer(_serialize_money, return_type=str)]
PositiveMoneyIn = Annotated[Decimal, BeforeValidator(_parse_positive_money)]
NonNegativeMoneyIn = Annotated[Decimal, BeforeValidator(_parse_money)]
NameIn = Annotated[str, BeforeValidator(_parse_name)]
DescriptionIn = Annotated[str | None, BeforeValidator(_parse_description)]
PastOrTodayDate = Annotated[date, BeforeValidator(_parse_past_or_today)]


class RequestModel(BaseModel):
    """Base de las solicitudes: campos desconocidos se rechazan."""

    model_config = ConfigDict(extra="forbid")


class ResponseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

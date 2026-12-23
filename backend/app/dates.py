"""Fechas de negocio en la zona horaria de Costa Rica (RN-15, RN-41)."""

import calendar
from datetime import date, datetime
from zoneinfo import ZoneInfo

CR_TZ = ZoneInfo("America/Costa_Rica")


def today_cr() -> date:
    return datetime.now(CR_TZ).date()


def month_bounds(day: date) -> tuple[date, date]:
    """Primer y último día del mes de `day`."""
    last = calendar.monthrange(day.year, day.month)[1]
    return day.replace(day=1), day.replace(day=last)

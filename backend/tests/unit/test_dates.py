"""RN-15: mes actual del día 1 al último día."""

from datetime import date

from app.dates import month_bounds


def test_month_bounds_regular_and_leap_years() -> None:
    assert month_bounds(date(2026, 11, 24)) == (date(2026, 11, 1), date(2026, 11, 30))
    assert month_bounds(date(2026, 12, 31)) == (date(2026, 12, 1), date(2026, 12, 31))
    assert month_bounds(date(2028, 2, 10)) == (date(2028, 2, 1), date(2028, 2, 29))
    assert month_bounds(date(2027, 2, 10)) == (date(2027, 2, 1), date(2027, 2, 28))

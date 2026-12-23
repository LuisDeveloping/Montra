from uuid import UUID

from sqlalchemy.orm import Session

from app.dates import month_bounds, today_cr
from app.domain.balances import available_to_save, summary_total
from app.repositories import accounts as accounts_repo
from app.repositories import movements as movements_repo
from app.repositories import savings as savings_repo
from app.schemas.summary import MonthMetrics, SummaryOut


def get_summary(session: Session, user_id: UUID) -> SummaryOut:
    """RF-10, RF-12, RN-06, RN-13."""
    today = today_cr()
    start, end = month_bounds(today)
    account_balances = accounts_repo.balances(session, user_id)
    envelope_balances = [r.balance for r in savings_repo.active_envelopes(session, user_id)]
    income, expense = movements_repo.month_totals(session, user_id, start, end)
    return SummaryOut(
        total_balance=summary_total(account_balances.values(), envelope_balances),
        accounts_count=len(account_balances),
        month=MonthMetrics(
            year=today.year,
            month=today.month,
            income=income,
            expense=expense,
            available_to_save=available_to_save(income, expense),
        ),
    )

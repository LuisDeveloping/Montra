from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AccountTransfer


def get(session: Session, user_id: UUID, transfer_id: UUID, *, lock: bool = False) -> AccountTransfer | None:
    stmt = select(AccountTransfer).where(AccountTransfer.id == transfer_id, AccountTransfer.user_id == user_id)
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    return session.scalars(stmt).one_or_none()

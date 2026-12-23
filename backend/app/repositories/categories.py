from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, MovementKind


def list_all(session: Session, kind: MovementKind | None = None) -> list[Category]:
    stmt = select(Category)
    if kind is not None:
        stmt = stmt.where(Category.kind == kind)
    return list(session.scalars(stmt.order_by(Category.kind, Category.sort_order)))


def get(session: Session, category_id: int) -> Category | None:
    return session.get(Category, category_id)

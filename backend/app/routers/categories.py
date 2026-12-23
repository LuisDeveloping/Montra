from typing import Annotated

from fastapi import APIRouter, Query

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.models import MovementKind
from app.repositories import categories as repo
from app.schemas.summary import CategoryOut

router = APIRouter(tags=["categorías"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(
    _: CurrentUserDep, session: SessionDep, kind: Annotated[MovementKind | None, Query()] = None
) -> list[CategoryOut]:
    """Lista fija de categorías (RN-50). Solo lectura."""
    return [CategoryOut(id=c.id, kind=c.kind, name=c.name, sort_order=c.sort_order) for c in repo.list_all(session, kind)]

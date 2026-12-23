from fastapi import APIRouter

from app.auth import CurrentUserDep
from app.db import SessionDep
from app.schemas.summary import SummaryOut
from app.services import summary as service

router = APIRouter(tags=["resumen"])


@router.get("/summary", response_model=SummaryOut)
def get_summary(user: CurrentUserDep, session: SessionDep) -> SummaryOut:
    return service.get_summary(session, user.id)

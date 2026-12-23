"""Conexión directa a PostgreSQL (T-01).

Cada petición corre en una transacción con el rol `authenticated` y los claims
del usuario, para que RLS actúe como segunda barrera. Además, todas las
consultas filtran por user_id de forma explícita.
"""

import json
from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.auth import CurrentUser, get_current_user
from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
    )


@lru_cache
def _session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False, autoflush=False)


def get_session(user: Annotated[CurrentUser, Depends(get_current_user)]) -> Iterator[Session]:
    claims = json.dumps({"sub": str(user.id), "role": "authenticated"})
    with _session_factory()() as session, session.begin():
        session.execute(text("set local role authenticated"))
        session.execute(text("select set_config('request.jwt.claims', :claims, true)"), {"claims": claims})
        yield session


# scope="function": el commit ocurre antes de enviar la respuesta.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]

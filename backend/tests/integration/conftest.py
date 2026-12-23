"""Pruebas de integración por router contra la base de Supabase.

Solo corren con RUN_INTEGRATION=1. Crean usuarios de prueba en auth.users y los
eliminan al terminar (ON DELETE CASCADE borra todos sus datos).
"""

import os
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

if os.environ.get("RUN_INTEGRATION") != "1":
    pytest.skip("Pruebas de integración desactivadas (usa RUN_INTEGRATION=1).", allow_module_level=True)

from app.auth import CurrentUser, get_current_user  # noqa: E402
from app.db import get_engine  # noqa: E402
from app.main import app  # noqa: E402


def _create_user(email: str) -> uuid.UUID:
    user_id = uuid.uuid4()
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "insert into auth.users (id, instance_id, aud, role, email) "
                "values (:id, '00000000-0000-0000-0000-000000000000', 'authenticated', 'authenticated', :email)"
            ),
            {"id": user_id, "email": email},
        )
    return user_id


def _delete_user(user_id: uuid.UUID) -> None:
    with get_engine().begin() as conn:
        conn.execute(text("delete from auth.users where id = :id"), {"id": user_id})


class Api:
    def __init__(self, client: TestClient, user: CurrentUser) -> None:
        self.client = client
        self.user = user

    def _as_user(self) -> None:
        app.dependency_overrides[get_current_user] = lambda: self.user

    def get(self, path: str, **kw):  # type: ignore[no-untyped-def]
        self._as_user()
        return self.client.get(f"/api/v1{path}", **kw)

    def post(self, path: str, json: object | None = None):  # type: ignore[no-untyped-def]
        self._as_user()
        return self.client.post(f"/api/v1{path}", json=json)

    def patch(self, path: str, json: object):  # type: ignore[no-untyped-def]
        self._as_user()
        return self.client.patch(f"/api/v1{path}", json=json)

    def delete(self, path: str):  # type: ignore[no-untyped-def]
        self._as_user()
        return self.client.delete(f"/api/v1{path}")


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _api_for(client: TestClient) -> Iterator[Api]:
    user_id = _create_user(f"test-{uuid.uuid4().hex[:10]}@montra.test")
    try:
        yield Api(client, CurrentUser(id=user_id, email=None))
    finally:
        _delete_user(user_id)


@pytest.fixture
def api(client: TestClient) -> Iterator[Api]:
    yield from _api_for(client)


@pytest.fixture
def other_api(client: TestClient) -> Iterator[Api]:
    yield from _api_for(client)


@pytest.fixture
def category_ids(api: Api) -> dict[str, int]:
    return {c["name"]: c["id"] for c in api.get("/categories").json()}

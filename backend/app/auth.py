"""Validación del JWT de Supabase Auth en cada petición protegida.

El proyecto firma los tokens con llaves asimétricas: se verifican con las llaves
públicas del endpoint JWKS, sin guardar ningún secreto en el backend.
"""

import logging
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from app.config import get_settings
from app.errors import UnauthorizedError

_bearer = HTTPBearer(auto_error=False)
_logger = logging.getLogger("uvicorn.error")
_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = PyJWKClient(get_settings().jwks_url, cache_keys=True, lifespan=600)
    return _jwks_client


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str | None


def decode_token(token: str) -> dict[str, object]:
    settings = get_settings()
    try:
        signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
        claims: dict[str, object] = jwt.decode(
            token,
            signing_key.key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
    except (jwt.PyJWTError, ValueError) as exc:
        # Solo el tipo y el motivo del fallo; nunca el token.
        _logger.warning("JWT rechazado: %s: %s", type(exc).__name__, exc)
        raise UnauthorizedError() from exc
    if claims.get("role") != "authenticated":
        _logger.warning("JWT rechazado: el rol no es authenticated")
        raise UnauthorizedError()
    return claims


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> CurrentUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError()
    claims = decode_token(credentials.credentials)
    try:
        user_id = UUID(str(claims["sub"]))
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError() from exc
    email = claims.get("email")
    return CurrentUser(id=user_id, email=email if isinstance(email, str) else None)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]

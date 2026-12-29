"""Formato único de errores (C-04): 401, 404, 409 reglas de negocio y 422 validación."""

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

BUSINESS_MESSAGES: dict[str, str] = {
    "insufficient_balance": "El origen no tiene saldo suficiente.",
    "negative_balance": "La operación dejaría un saldo en negativo.",
    "bank_account_missing": "Primero crea la cuenta del banco correspondiente.",
    "duplicate_bank": "Ya existe una cuenta de ese banco.",
    "duplicate_name": "Ya existe uno activo con ese nombre.",
    "account_has_movements": "La cuenta tiene movimientos y no se puede eliminar.",
    "account_has_transfers": "La cuenta tiene transferencias entre cuentas y no se puede eliminar.",
    "account_has_savings": "La cuenta tiene sobres u objetivos y no se puede eliminar.",
    "envelope_not_empty": "El sobre tiene saldo. Sácalo antes de eliminarlo.",
    "goal_not_empty": "El objetivo tiene saldo y no se puede eliminar.",
    "goal_closed": "El objetivo está cerrado.",
    "goal_empty": "El objetivo no tiene saldo para retirar.",
    "closing_transfer_locked": "El retiro que cerró un objetivo no se puede eliminar.",
    "savings_deleted": "La transferencia pertenece a un sobre u objetivo eliminado.",
}


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []


class BusinessRuleError(AppError):
    """Una regla de negocio bloquea la operación (409)."""

    def __init__(self, code: str, message: str | None = None) -> None:
        super().__init__(409, code, message or BUSINESS_MESSAGES.get(code, "Operación no permitida."))


class NotFoundError(AppError):
    def __init__(self) -> None:
        super().__init__(404, "not_found", "No se encontró el recurso.")


class UnauthorizedError(AppError):
    def __init__(self) -> None:
        super().__init__(401, "unauthorized", "La sesión no es válida o expiró.")


class FieldValidationError(AppError):
    """Error de validación detectado en el servicio (por ejemplo, categoría de otro tipo)."""

    def __init__(self, field: str, message: str) -> None:
        super().__init__(
            422,
            "validation_error",
            "Los datos enviados no son válidos.",
            [{"field": field, "message": message}],
        )


def _body(code: str, message: str, details: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"error": {"code": code, "message": message, "details": details or []}}


def _validation_details(exc: RequestValidationError) -> list[dict[str, Any]]:
    details: list[dict[str, Any]] = []
    for err in exc.errors():
        loc = [str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path")]
        field = ".".join(loc) or "body"
        err_type = err.get("type", "")
        if err_type == "missing":
            message = "Campo obligatorio."
        elif err_type == "extra_forbidden":
            message = "Campo no permitido."
        elif err_type == "value_error":
            message = str(err.get("msg", "")).removeprefix("Value error, ")
        elif err_type in ("enum", "literal_error"):
            message = "Valor no permitido."
        else:
            message = "Valor inválido."
        details.append({"field": field, "message": message})
    return details


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=_body(exc.code, exc.message, exc.details))

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_body("validation_error", "Los datos enviados no son válidos.", _validation_details(exc)),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return JSONResponse(status_code=404, content=_body("not_found", "No se encontró el recurso."))
        if exc.status_code == 401:
            return JSONResponse(status_code=401, content=_body("unauthorized", "La sesión no es válida o expiró."))
        if exc.status_code == 405:
            return JSONResponse(status_code=405, content=_body("method_not_allowed", "Método no permitido."))
        return JSONResponse(status_code=exc.status_code, content=_body("http_error", str(exc.detail)))

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse(status_code=500, content=_body("internal_error", "Ocurrió un error inesperado."))

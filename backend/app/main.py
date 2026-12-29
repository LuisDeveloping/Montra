from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import register_error_handlers
from app.routers import account_transfers, accounts, categories, movements, savings, summary


def create_app() -> FastAPI:
    app = FastAPI(title="Montra API", version="1.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_error_handlers(app)

    api = APIRouter(prefix="/api/v1")
    api.include_router(summary.router)
    api.include_router(accounts.router)
    api.include_router(categories.router)
    api.include_router(movements.router)
    api.include_router(savings.router)
    api.include_router(account_transfers.router)
    app.include_router(api)
    return app


app = create_app()

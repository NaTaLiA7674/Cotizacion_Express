import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from sqlalchemy import select, update

from app.api.public.router import router as public_router
from app.api.v1.auth_router import router as auth_router
from app.api.v1.catalog_router import router as catalog_router
from app.api.v1.customers_router import router as customers_router
from app.api.v1.errors import register_error_handlers
from app.api.v1.platform_router import router as platform_router
from app.api.v1.quotes_router import router as quotes_router
from app.api.v1.telegram_router import router as telegram_router
from app.api.v1.tenant_router import router as tenant_router
from app.application.expiration_worker import expiration_loop
from app.application.telegram_service import TelegramService
from app.infrastructure.db import models
from app.infrastructure.db.session import SessionLocal
from app.infrastructure.logging import configure_logging
from app.infrastructure.telegram.httpx_telegram import HttpxTelegram
from app.settings import Settings, get_settings

logger = logging.getLogger(__name__)


def _telegram_offset() -> int | None:
    with SessionLocal() as db:
        value = db.execute(
            select(models.telegram_state.c.value).where(models.telegram_state.c.key == "telegram_offset")
        ).scalar_one_or_none()
    return int(value) if value else None


def _save_telegram_offset(offset: int) -> None:
    with SessionLocal() as db:
        result = db.execute(
            update(models.telegram_state)
            .where(models.telegram_state.c.key == "telegram_offset")
            .values(value=str(offset))
        )
        if result.rowcount == 0:
            db.execute(
                models.telegram_state.insert().values(key="telegram_offset", value=str(offset))
            )
        db.commit()


def _process_telegram_update(update: dict, settings: Settings, port) -> None:
    with SessionLocal() as db:
        TelegramService(db, settings, port).handle_webhook(update)


async def _poll_telegram(app: FastAPI, settings: Settings) -> None:
    port = getattr(app.state, "telegram_port", None) or HttpxTelegram(settings.telegram_bot_token.get_secret_value())
    while True:
        try:
            offset = _telegram_offset()
            updates = await asyncio.to_thread(port.get_updates, offset, 10)
            for item in updates:
                try:
                    await asyncio.to_thread(_process_telegram_update, item, settings, port)
                except Exception:
                    logger.exception("No se pudo procesar una actualización de Telegram")
                _save_telegram_offset(int(item.get("update_id", 0)) + 1)
            if not updates:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Error en el polling de Telegram")
            await asyncio.sleep(5)


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or get_settings()
    configure_logging(active_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = None
        stop_event = asyncio.Event()
        expiration_task = asyncio.create_task(expiration_loop(stop_event))
        if active_settings.telegram_enabled:
            if not active_settings.telegram_mini_app_url:
                logger.warning("TELEGRAM_MINI_APP_URL no configurada; el bot no podrá abrir la Mini App")
            try:
                port = getattr(app.state, "telegram_port", None) or HttpxTelegram(active_settings.telegram_bot_token.get_secret_value())
                with SessionLocal() as db:
                    TelegramService(db, active_settings, port).register_commands()
            except Exception:
                logger.exception("No se pudo registrar comandos de Telegram")
        if active_settings.telegram_enabled and active_settings.telegram_mode == "polling":
            task = asyncio.create_task(_poll_telegram(app, active_settings))
        yield
        stop_event.set()
        for current in (task, expiration_task):
            if current:
                current.cancel()
                with suppress(asyncio.CancelledError):
                    await current

    app = FastAPI(
        title="Cotización Express API",
        version="1.0.0",
        servers=[{"url": active_settings.public_base_url}],
        lifespan=lifespan,
    )
    app.state.settings = active_settings
    register_error_handlers(app)

    @app.middleware("http")
    async def correlation_id_middleware(request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-Id") or str(uuid4())
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Correlation-Id"] = correlation_id
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health", operation_id="API-044", tags=["infra"])
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok", "version": "1.0.0"})

    app.include_router(auth_router)
    app.include_router(platform_router)
    app.include_router(tenant_router)
    app.include_router(catalog_router)
    app.include_router(customers_router)
    app.include_router(quotes_router)
    app.include_router(public_router)
    app.include_router(telegram_router)

    def custom_openapi() -> dict:
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            servers=app.servers,
            routes=app.routes,
        )
        idempotent = {
            "API-002", "API-006", "API-008", "API-010", "API-011", "API-013", "API-015",
            "API-017", "API-019", "API-020", "API-022", "API-024", "API-026", "API-027",
            "API-028", "API-029", "API-030", "API-034", "API-035", "API-038", "API-040",
            "API-043", "API-045", "API-051",
        }
        versioned = {"API-026", "API-028", "API-029", "API-038", "API-051"}
        csrf = {
            "API-002", "API-006", "API-008", "API-010", "API-011", "API-013", "API-015",
            "API-017", "API-019", "API-020", "API-022", "API-024", "API-026", "API-027",
            "API-028", "API-029", "API-030", "API-033", "API-034", "API-035", "API-040",
            "API-045", "API-046", "API-049", "API-050", "API-051", "API-054",
        }
        headers = {
            "Idempotency-Key": {"description": "Clave única del cliente", "required": True, "schema": {"type": "string"}},
            "If-Match": {"description": "Versión optimista de la entidad", "required": True, "schema": {"type": "string"}},
            "X-CSRF-Token": {"description": "Token CSRF igual a la cookie csrf", "required": True, "schema": {"type": "string"}},
        }
        for methods in schema.get("paths", {}).values():
            for operation in methods.values():
                if not isinstance(operation, dict):
                    continue
                operation_id = operation.get("operationId")
                parameters = operation.setdefault("parameters", [])
                existing = {item.get("name") for item in parameters}
                wanted = []
                if operation_id in idempotent:
                    wanted.append("Idempotency-Key")
                if operation_id in versioned:
                    wanted.append("If-Match")
                if operation_id in csrf:
                    wanted.append("X-CSRF-Token")
                for name in wanted:
                    if name not in existing:
                        parameters.append({"name": name, "in": "header", **headers[name]})
        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi

    return app


app = create_app()

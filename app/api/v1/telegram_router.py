import hmac

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_internal_context
from app.api.schemas.telegram import TelegramLinkView, TelegramSendView, TelegramWebhookResponse
from app.api.v1.common import idempotency_scope, if_match_version, require_idempotency_key
from app.application.idempotency_service import IdempotencyService
from app.application.telegram_service import TelegramService
from app.domain.errors import NotFoundError, UnauthorizedError
from app.domain.ports import TelegramPort
from app.infrastructure.telegram.fake_telegram import FakeTelegram
from app.infrastructure.telegram.httpx_telegram import HttpxTelegram

router = APIRouter(tags=["telegram"])


def get_telegram_port(request: Request) -> TelegramPort:
    override = getattr(request.app.state, "telegram_port", None)
    if override:
        return override
    settings = request.app.state.settings
    if settings.telegram_enabled and settings.telegram_bot_token:
        return HttpxTelegram(settings.telegram_bot_token.get_secret_value())
    return FakeTelegram()


@router.post("/api/v1/customers/{customer_id}/telegram/link", operation_id="API-049", response_model=TelegramLinkView, status_code=201)
def create_link(
    customer_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
    port: TelegramPort = Depends(get_telegram_port),
) -> TelegramLinkView:
    service = TelegramService(db, request.app.state.settings, port)
    return TelegramLinkView(**service.create_link(context, customer_id))


@router.delete("/api/v1/customers/{customer_id}/telegram", operation_id="API-050", status_code=204)
def unlink(
    customer_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
    port: TelegramPort = Depends(get_telegram_port),
):
    TelegramService(db, request.app.state.settings, port).unlink(context, customer_id)
    return None


@router.post("/api/v1/quotes/{quote_id}/share/telegram", operation_id="API-051", response_model=TelegramSendView)
def send_telegram(
    quote_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
    port: TelegramPort = Depends(get_telegram_port),
) -> TelegramSendView:
    expected = if_match_version(request)
    key = require_idempotency_key(request)
    service = TelegramService(db, request.app.state.settings, port)
    result = IdempotencyService(db).execute(
        "API-051",
        idempotency_scope(context, "API-051", key),
        key,
        {"quote_id": quote_id, "version": expected},
        lambda: service.send_quote(context, quote_id, expected, key),
    )
    return TelegramSendView(**result)


@router.post("/telegram/webhook", operation_id="API-052", response_model=TelegramWebhookResponse)
async def webhook(
    request: Request,
    payload: dict,
    db: Session = Depends(get_db),
    port: TelegramPort = Depends(get_telegram_port),
) -> TelegramWebhookResponse:
    settings = request.app.state.settings
    if settings.telegram_mode != "webhook":
        raise NotFoundError("Webhook de Telegram no habilitado")
    secret = settings.telegram_webhook_secret
    provided = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if not secret or not provided or not hmac.compare_digest(provided, secret.get_secret_value()):
        raise UnauthorizedError("Secret de webhook inválido")
    TelegramService(db, settings, port).handle_webhook(payload)
    return TelegramWebhookResponse(ok=True)

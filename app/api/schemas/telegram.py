from typing import Literal

from pydantic import BaseModel


class TelegramLinkView(BaseModel):
    deep_link: str
    expires_at: str


class TelegramSendView(BaseModel):
    share_id: str
    channel: Literal["TELEGRAM"]
    delivered_at: str


class TelegramWebhookResponse(BaseModel):
    ok: bool


class TelegramMiniAppSessionRequest(BaseModel):
    initData: str


class TelegramMiniAppSessionResponse(BaseModel):
    csrf_token: str
    role: str
    tenant_id: str


class TelegramMiniAppLinkResponse(BaseModel):
    linked: bool

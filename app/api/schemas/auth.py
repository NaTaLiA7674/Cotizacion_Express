from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.common import MoneyString, PercentString


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)


class LoginResponse(BaseModel):
    user_id: str
    role: Literal["PLATFORM_ADMIN", "BUSINESS_ADMIN", "SELLER"]
    tenant_id: str | None
    csrf_token: str


class Features(BaseModel):
    telegram_enabled: bool


class SessionResponse(BaseModel):
    user_id: str
    role: Literal["PLATFORM_ADMIN", "BUSINESS_ADMIN", "SELLER"]
    tenant_id: str | None
    full_name: str
    csrf_token: str
    features: Features


class ForgotRequest(BaseModel):
    email: str


class ResetRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8)

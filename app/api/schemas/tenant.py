from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.common import MoneyString


class AdminCreate(BaseModel):
    full_name: str
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class TenantCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    razon_social: str
    nit: str
    email_contacto: str
    telefono_contacto: str | None = None
    direccion: str | None = None
    contacto_nombre: str | None = None
    admin: AdminCreate


class TenantCreated(BaseModel):
    tenant_id: str
    admin_user_id: str


class TenantStateRequest(BaseModel):
    active: bool
    reason: str | None = None


class TenantSettingsView(BaseModel):
    razon_social: str
    nit: str
    email_contacto: str
    telefono_contacto: str | None = None
    direccion: str | None = None
    contacto_nombre: str | None = None
    logo_mime: str | None = None
    primary_color: str
    days_valid: int
    quote_prefix: str
    order_prefix: str
    conditions: str
    currency: str
    timezone: str
    conversion_enabled: bool
    pricing_rules_json: str = "{}"
    pricing_rules_version: str = "v1"
    default_template_key: str = "default"


class TenantSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    razon_social: str | None = None
    identificacion: str | None = None
    email_contacto: str | None = None
    telefono_contacto: str | None = None
    direccion: str | None = None
    contacto_nombre: str | None = None
    logo: str | None = None
    primary_color: str | None = None
    days_valid: int | None = Field(default=None, ge=1, le=90)
    quote_prefix: str | None = None
    order_prefix: str | None = None
    conditions: str | None = None
    conversion_enabled: bool | None = None
    pricing_rules_json: str | None = None
    pricing_rules_version: str | None = None
    default_template_key: str | None = None


class UserView(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    state: str


class UserCreate(BaseModel):
    full_name: str
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)
    role: Literal["BUSINESS_ADMIN", "SELLER"]


class UserUpdate(BaseModel):
    state: Literal["ACTIVE", "INACTIVE"] | None = None
    role: Literal["BUSINESS_ADMIN", "SELLER"] | None = None


class ResetTokenView(BaseModel):
    reset_url: str

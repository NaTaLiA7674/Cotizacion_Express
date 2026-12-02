from decimal import Decimal, InvalidOperation
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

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
    initial_password: str | None = None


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
    discount_presets: list[str] = Field(default_factory=list)


class TenantSettingsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    razon_social: str | None = None
    identificacion: str | None = None
    email_contacto: str | None = None
    telefono_contacto: str | None = None
    direccion: str | None = None
    contacto_nombre: str | None = None
    logo: str | None = None
    remove_logo: bool | None = None
    primary_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    days_valid: int | None = Field(default=None, ge=1, le=90)
    quote_prefix: str | None = None
    order_prefix: str | None = None
    conditions: str | None = None
    conversion_enabled: bool | None = None
    pricing_rules_json: str | None = None
    pricing_rules_version: str | None = None
    default_template_key: Literal["default", "compact"] | None = None
    discount_presets: list[str] | None = None

    @field_validator("discount_presets")
    @classmethod
    def validate_discount_presets(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return None
        normalized: list[str] = []
        seen: set[str] = set()
        for value in values:
            normalized_input = value.strip()
            if not re.fullmatch(r"(?:\d{1,2}(?:\.\d{1,2})?|100(?:\.0{1,2})?)", normalized_input):
                raise ValueError("Cada descuento debe ser un porcentaje válido")
            try:
                percentage = Decimal(normalized_input)
            except (InvalidOperation, ValueError):
                raise ValueError("Cada descuento debe ser un porcentaje válido") from None
            if not percentage.is_finite() or percentage < 0 or percentage > 100:
                raise ValueError("Los porcentajes deben estar entre 0 y 100")
            if percentage != percentage.quantize(Decimal("0.01")):
                raise ValueError("Los porcentajes admiten máximo dos decimales")
            canonical = f"{percentage:.2f}"
            if canonical in seen:
                raise ValueError("No se permiten porcentajes repetidos")
            seen.add(canonical)
            normalized.append(canonical)
        return sorted(normalized, key=Decimal)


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

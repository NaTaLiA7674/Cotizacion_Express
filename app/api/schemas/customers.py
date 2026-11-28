from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.api.schemas.common import MoneyString, PercentString


class TelegramStatus(BaseModel):
    status: Literal["NONE", "PENDING", "LINKED", "BLOCKED"]
    linked_at: str | None = None


class CustomerCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str
    nit: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class CustomerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = None
    nit: str | None = None
    email: str | None = None
    telefono: str | None = None
    direccion: str | None = None


class CustomerView(BaseModel):
    id: str
    nombre: str
    nit: str | None
    email: str | None
    telefono: str | None
    direccion: str | None
    telegram: TelegramStatus

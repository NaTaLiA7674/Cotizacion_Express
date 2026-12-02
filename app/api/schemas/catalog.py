from pydantic import BaseModel, ConfigDict

from app.api.schemas.common import MoneyString


class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    position: int = 0


class CategoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    position: int | None = None
    active: bool | None = None


class CategoryView(BaseModel):
    id: str
    name: str
    position: int


class TaxCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    rate: str
    active: bool = True


class TaxUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    rate: str | None = None
    active: bool | None = None


class TaxView(BaseModel):
    id: str
    name: str
    rate: str
    active: bool


class CatalogItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: str | None = None
    sku: str
    name: str
    description: str = ""
    reference: str | None = None
    unit: str = "unidad"
    unit_price: MoneyString = "0.00"
    default_tax_id: str | None = None
    active: bool = True


class CatalogItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: str | None = None
    sku: str | None = None
    name: str | None = None
    description: str | None = None
    reference: str | None = None
    unit: str | None = None
    unit_price: MoneyString | None = None
    default_tax_id: str | None = None
    active: bool | None = None


class CatalogItemView(BaseModel):
    id: str
    category_id: str | None
    sku: str
    name: str
    description: str
    reference: str | None
    unit: str
    unit_price: MoneyString
    default_tax_id: str | None
    active: bool

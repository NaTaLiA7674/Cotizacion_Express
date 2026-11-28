from pydantic import BaseModel, ConfigDict

from app.api.schemas.common import MoneyString


class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    position: int = 0


class CategoryView(BaseModel):
    id: str
    name: str
    position: int


class TaxCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    rate: str
    active: bool = True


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
    reference: str | None = None
    unit: str = "unidad"
    unit_price: MoneyString = "0.00"
    default_tax_id: str | None = None
    active: bool = True


class CatalogItemView(BaseModel):
    id: str
    category_id: str | None
    sku: str
    name: str
    reference: str | None
    unit: str
    unit_price: MoneyString
    default_tax_id: str | None
    active: bool

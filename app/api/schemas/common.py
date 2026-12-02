from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field

MoneyString = Annotated[str, Field(pattern=r"^\d+\.\d{2}$")]
PercentString = Annotated[str, Field(pattern=r"^\d{1,3}\.\d{2}$")]
T = TypeVar("T")


class Money(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: MoneyString
    currency: Literal["COP"] = "COP"


class Totals(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subtotal: Money
    line_discounts: Money
    global_discount: Money
    taxable_base: Money
    taxes: Money
    total: Money


class QuoteLineView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    catalog_item_id: str | None = None
    description: str
    unit: str
    quantity: int
    unit_price: Money
    discount: Money
    line_total: Money
    tax_rate: str


class QuoteAdditionalView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    description: str
    unit: str
    amount: Money
    taxable: bool
    tax_rate: str
    tax: Money
    total: Money


class QuoteWarning(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    field: str | None = None


class QuoteVersionView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    base_id: str
    version_number: int
    status: str
    quote_number: str | None = None
    customer_id: str
    seller_id: str
    issue_date: str | None = None
    share_date: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    valid_until: str | None = None
    conditions: str = ""
    notes: str = ""
    lines: list[QuoteLineView] = Field(default_factory=list)
    additional_charges: list[QuoteAdditionalView] = Field(default_factory=list)
    totals: Totals
    version: int
    has_pdf: bool = False
    public_token_state: str | None = None
    global_discount_bp: int = 0
    warnings: list[QuoteWarning] = Field(default_factory=list)


class Page(BaseModel, Generic[T]):
    items: list[Any]
    next_cursor: str | None = None
    has_more: bool = False


class ProblemFieldError(BaseModel):
    field: str
    message: str


class Problem(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: str
    correlation_id: str
    field_errors: list[ProblemFieldError] = Field(default_factory=list)


class Health(BaseModel):
    status: Literal["ok"]
    version: str


class IdResponse(BaseModel):
    id: str

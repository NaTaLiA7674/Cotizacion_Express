from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.common import Money, PercentString, QuoteVersionView, Totals


class DiscountRequest(BaseModel):
    type: Literal["PERCENT"]
    value: PercentString


class GlobalDiscountRequest(BaseModel):
    type: Literal["PERCENT"]
    value: PercentString


class LineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    catalog_item_id: str | None = None
    description: str
    unit: str = "unidad"
    quantity: int = Field(gt=0)
    unit_price: Money
    line_discount: DiscountRequest | None = None
    tax_rate: PercentString | None = None


class AdditionalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["AJUSTE", "ENVIO", "OTRO"] = "OTRO"
    description: str
    unit: str = "unidad"
    amount: Money
    taxable: bool = False
    tax_rate: PercentString = "0.00"


class QuoteCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: str
    seller_id: str
    lines: list[LineRequest]
    additional_charges: list[AdditionalRequest] = Field(default_factory=list)
    global_discount: GlobalDiscountRequest | None = None
    conditions: str = ""
    notes: str = ""
    valid_until: str | None = None


class QuotePatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_id: str | None = None
    seller_id: str | None = None
    lines: list[LineRequest] | None = None
    additional_charges: list[AdditionalRequest] | None = None
    global_discount: GlobalDiscountRequest | None = None
    conditions: str | None = None
    notes: str | None = None
    valid_until: str | None = None


class IssueRequest(BaseModel):
    valid_until: str | None = None


class ShareRequest(BaseModel):
    channel: Literal["MANUAL", "WHATSAPP", "OTRO"]
    recipient: str | None = None
    note: str | None = None


class PublicLinkRequest(BaseModel):
    reason: Literal["LINK_LOST", "USER_REQUEST"] | None = None


class PublicLinkView(BaseModel):
    quote_version_id: str
    public_url: str
    public_token_state: Literal["DISABLED", "ENABLED"]
    expires_at_action: str


class ShareView(BaseModel):
    quote_version_id: str
    status: str
    public_token_state: str
    token_prefix: str
    expires_at_read: str
    expires_at_action: str
    replaced_version_id: str | None = None
    replacement_skipped_reason: str | None = None
    provider_verified: bool


class ResponseRequest(BaseModel):
    type: Literal["ACEPTAR", "RECHAZAR", "AJUSTAR"]
    note: str | None = None
    occurred_at: str | None = None
    channel: Literal["PORTAL", "TELEFONO", "WHATSAPP", "PRESENCIAL", "OTRO"] = "TELEFONO"


class CancelRequest(BaseModel):
    reason: str


class NewVersionRequest(BaseModel):
    reason: str


class DuplicateRequest(BaseModel):
    include: list[str] = Field(default_factory=lambda: ["lines", "conditions"])
    note: str | None = None


class QuoteHistoryView(BaseModel):
    versions: list[QuoteVersionView]
    events: list[dict]


class QuoteCalculationPreview(BaseModel):
    totals: Totals


class PreviewRequest(BaseModel):
    lines: list[LineRequest] | None = None


class OrderStateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: Literal["PENDIENTE", "EN_PROCESO", "COMPLETADO", "CANCELADO", "CONFIRMADO", "FACTURADO", "ANULADO"]
    reason: str | None = None

from typing import Literal

from pydantic import BaseModel

from app.api.schemas.common import QuoteAdditionalView, Totals


class PublicQuoteView(BaseModel):
    quote_number: str
    status: str
    customer_nombre: str
    issue_date: str
    valid_until: str
    lines: list[dict]
    additional_charges: list[QuoteAdditionalView]
    totals: Totals
    conditions: str
    can_respond: bool
    can_request_adjustment: bool


class PublicResponseRequest(BaseModel):
    type: Literal["ACEPTAR", "RECHAZAR", "AJUSTAR"]
    note: str | None = None


class PublicResponseView(BaseModel):
    status: str
    response_id: str

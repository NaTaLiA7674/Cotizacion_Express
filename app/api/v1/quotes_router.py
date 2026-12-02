from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_db, get_internal_context, require_admin
from app.api.schemas.common import Page
from app.api.schemas.quotes import (
    CancelRequest,
    DuplicateRequest,
    IssueRequest,
    NewVersionRequest,
    OrderStateUpdate,
    QuoteCreateRequest,
    QuoteCalculationPreview,
    QuoteHistoryView,
    QuotePatchRequest,
    PublicLinkRequest,
    PublicLinkView,
    ResponseRequest,
    ShareRequest,
    ShareView,
)
from app.api.schemas.common import QuoteVersionView
from app.api.v1.common import idempotency_scope, if_match_version, require_idempotency_key
from app.application.idempotency_service import IdempotencyService
from app.application.order_service import OrderService
from app.application.public_quote_service import PublicQuoteService
from app.application.quote_service import QuoteService
from app.application.report_service import ReportService
from app.application.sharing_service import SharingService
from app.infrastructure.db import models

router = APIRouter(prefix="/api/v1", tags=["quotes"])


def _service(request: Request, db: Session) -> QuoteService:
    return QuoteService(db, request.app.state.settings)


def _idempotent(request: Request, db: Session, endpoint: str, context, payload: dict, handler):
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, endpoint, key)
    return IdempotencyService(db).execute(endpoint, scope, key, payload, handler)


@router.get("/quotes", operation_id="API-023", response_model=Page[QuoteVersionView])
def list_quotes(
    limit: int = 100,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> Page[QuoteVersionView]:
    items = _service_from_db(db, context).list(context, limit)
    return Page[QuoteVersionView](items=items)


def _service_from_db(db: Session, context) -> QuoteService:
    from app.settings import get_settings

    return QuoteService(db, get_settings())


@router.post("/quotes", operation_id="API-024", response_model=QuoteVersionView, status_code=201)
def create_quote(
    payload: QuoteCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    result = _idempotent(request, db, "API-024", context, payload.model_dump(), lambda: _service(request, db).create(context, payload))
    return QuoteVersionView(**result)


@router.post("/quotes/preview", operation_id="API-055", response_model=QuoteCalculationPreview)
def calculate_quote_preview(
    payload: QuoteCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteCalculationPreview:
    return QuoteCalculationPreview(**_service(request, db).calculate_preview(context, payload))


@router.get("/quotes/{quote_id}", operation_id="API-025", response_model=QuoteVersionView)
def get_quote(
    quote_id: str,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    from app.settings import get_settings

    return QuoteVersionView(**QuoteService(db, get_settings()).get(context, quote_id))


@router.patch("/quotes/{quote_id}", operation_id="API-026", response_model=QuoteVersionView)
def update_quote(
    quote_id: str,
    payload: QuotePatchRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    expected = if_match_version(request)
    result = _idempotent(
        request,
        db,
        "API-026",
        context,
        {"quote_id": quote_id, "version": expected, **payload.model_dump(exclude_unset=True)},
        lambda: _service(request, db).update(context, quote_id, expected, payload),
    )
    return QuoteVersionView(**result)


@router.post("/quotes/{quote_id}/cancel", operation_id="API-027", response_model=QuoteVersionView)
def cancel_quote(
    quote_id: str,
    payload: CancelRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    result = _idempotent(
        request,
        db,
        "API-027",
        context,
        {"quote_id": quote_id, **payload.model_dump()},
        lambda: _service(request, db).cancel(context, quote_id, payload.reason),
    )
    return QuoteVersionView(**result)


@router.post("/quotes/{quote_id}/issue", operation_id="API-028", response_model=QuoteVersionView)
def issue_quote(
    quote_id: str,
    payload: IssueRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    expected = if_match_version(request)
    result = _idempotent(
        request,
        db,
        "API-028",
        context,
        {"quote_id": quote_id, "version": expected, **payload.model_dump()},
        lambda: _service(request, db).issue(context, quote_id, expected, payload.valid_until),
    )
    return QuoteVersionView(**result)


@router.post("/quotes/{quote_id}/share", operation_id="API-029", response_model=ShareView)
def share_quote(
    quote_id: str,
    payload: ShareRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> ShareView:
    expected = if_match_version(request)
    service = SharingService(db, request.app.state.settings.public_base_url)
    result = _idempotent(
        request,
        db,
        "API-029",
        context,
        {"quote_id": quote_id, "version": expected, **payload.model_dump()},
        lambda: service.share(context, quote_id, expected, payload.channel, payload.recipient, payload.note),
    )
    return ShareView(**result)


@router.post("/quotes/{quote_id}/new-version", operation_id="API-030", response_model=QuoteVersionView, status_code=201)
def new_version(
    quote_id: str,
    payload: NewVersionRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    result = _idempotent(
        request,
        db,
        "API-030",
        context,
        {"quote_id": quote_id, **payload.model_dump()},
        lambda: _service(request, db).new_version(context, quote_id, payload.reason),
    )
    return QuoteVersionView(**result)


@router.get("/quotes/{quote_id}/history", operation_id="API-031", response_model=QuoteHistoryView)
def history(
    quote_id: str,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteHistoryView:
    from app.settings import get_settings

    return QuoteHistoryView(**QuoteService(db, get_settings()).history(context, quote_id))


@router.get("/quotes/{quote_id}/pdf", operation_id="API-032")
def pdf(
    quote_id: str,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> Response:
    from app.settings import get_settings

    content, number = QuoteService(db, get_settings()).pdf(context, quote_id)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{number}.pdf"'})


@router.post("/quotes/{quote_id}/public-link", operation_id="API-033", response_model=PublicLinkView)
def public_link(
    quote_id: str,
    payload: PublicLinkRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> PublicLinkView:
    service = SharingService(db, request.app.state.settings.public_base_url)
    return PublicLinkView(**service.create_public_link(context, quote_id, payload.reason))


@router.get("/quotes/{quote_id}/sharing-history")
def sharing_history(
    quote_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> list[dict]:
    service = SharingService(db, request.app.state.settings.public_base_url)
    return service.history(context, quote_id)


@router.post("/quotes/{quote_id}/responses", operation_id="API-034")
def manual_response(
    quote_id: str,
    payload: ResponseRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> dict:
    key = require_idempotency_key(request)
    result = IdempotencyService(db).execute(
        "API-034",
        idempotency_scope(context, "API-034", key),
        key,
        {"quote_id": quote_id, **payload.model_dump()},
        lambda: PublicQuoteService(db).respond(
            token=None,
            response_type=payload.type,
            note=payload.note,
            occurred_at=payload.occurred_at,
            channel=payload.channel,
            idempotency_key=key,
            context=context,
            quote_id=quote_id,
        ),
    )
    return result


@router.post("/quotes/{quote_id}/convert-to-order", operation_id="API-035")
def convert_to_order(
    quote_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> dict:
    return _idempotent(
        request,
        db,
        "API-035",
        context,
        {"quote_id": quote_id},
        lambda: OrderService(db).convert(context, quote_id),
    )


@router.post("/quotes/{quote_id}/duplicate", operation_id="API-040", response_model=QuoteVersionView)
def duplicate_quote(
    quote_id: str,
    payload: DuplicateRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> QuoteVersionView:
    result = _idempotent(
        request,
        db,
        "API-040",
        context,
        {"quote_id": quote_id, **payload.model_dump()},
        lambda: _service(request, db).duplicate(context, quote_id),
    )
    return QuoteVersionView(**result)


@router.post("/quotes/{quote_id}/preview", operation_id="API-046")
def preview_quote(
    quote_id: str,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> Response:
    from app.settings import get_settings

    content = QuoteService(db, get_settings()).preview(context, quote_id)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": 'inline; filename="preview.pdf"'})


@router.get("/orders", operation_id="API-036")
def list_orders(db: Session = Depends(get_db), context=Depends(get_internal_context)) -> list[dict]:
    return OrderService(db).list(context.tenant_id)


@router.get("/orders/{order_id}", operation_id="API-037")
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> dict:
    return OrderService(db).get(context.tenant_id, order_id)


@router.patch("/orders/{order_id}", operation_id="API-038")
def update_order(
    order_id: str,
    payload: OrderStateUpdate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> dict:
    expected = if_match_version(request)
    return _idempotent(
        request,
        db,
        "API-038",
        context,
        {"order_id": order_id, "version": expected, **payload.model_dump()},
        lambda: OrderService(db).update_state(context, order_id, expected, payload.state, payload.reason),
    )


@router.get("/reports/quote-metrics", operation_id="API-039")
def metrics(
    from_date: str | None = None,
    to_date: str | None = None,
    customer_id: str | None = None,
    seller_id: str | None = None,
    status: str | None = None,
    min_total: int | None = None,
    max_total: int | None = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> dict:
    effective_seller = seller_id if context.is_admin else context.user_id
    return ReportService(db).quote_metrics(
        context.tenant_id,
        seller_id=effective_seller,
        date_from=from_date,
        date_to=to_date,
        customer_id=customer_id,
        status=status,
        min_total=min_total,
        max_total=max_total,
        page=page,
        page_size=page_size,
    )


@router.get("/audit-events", operation_id="API-047")
def audit_events(
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> list[dict]:
    rows = db.execute(
        select(models.audit_logs).where(models.audit_logs.c.tenant_id == context.tenant_id)
    ).mappings().all()
    return [dict(row) for row in rows]

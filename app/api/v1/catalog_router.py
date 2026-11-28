from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin, get_internal_context
from app.api.schemas.catalog import (
    CategoryCreate,
    CategoryView,
    CatalogItemCreate,
    CatalogItemView,
    TaxCreate,
    TaxView,
)
from app.api.v1.common import idempotency_scope, require_idempotency_key
from app.application.catalog_service import CatalogService
from app.application.idempotency_service import IdempotencyService
from app.domain.money import Money

router = APIRouter(prefix="/api/v1", tags=["catalog"])


def _item_view(row: dict) -> CatalogItemView:
    return CatalogItemView(
        id=row["id"],
        category_id=row["category_id"],
        sku=row["sku"],
        name=row["name"],
        reference=row["reference"],
        unit=row["unit"],
        unit_price=Money.from_cents(row["unit_price_cents"]).to_string(),
        default_tax_id=row["default_tax_id"],
        active=bool(row["active"]),
    )


def _tax_view(row: dict) -> TaxView:
    return TaxView(
        id=row["id"],
        name=row["name"],
        rate=f"{row['rate_bp'] / 100:.2f}",
        active=bool(row["active"]),
    )


@router.get("/categories", operation_id="API-016", response_model=list[CategoryView])
def list_categories(db: Session = Depends(get_db), context=Depends(get_internal_context)) -> list[CategoryView]:
    return [CategoryView(**row) for row in CatalogService(db).list_categories(context.tenant_id)]


@router.post("/categories", operation_id="API-017", response_model=CategoryView, status_code=201)
def create_category(
    payload: CategoryCreate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> CategoryView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-017", key)
    service = CatalogService(db)
    result = IdempotencyService(db).execute(
        "API-017", scope, key, payload.model_dump(), lambda: service.create_category(context, payload)
    )
    return CategoryView(**result)


@router.get("/catalog-items", operation_id="API-018", response_model=list[CatalogItemView])
def list_items(db: Session = Depends(get_db), context=Depends(get_internal_context)) -> list[CatalogItemView]:
    return [_item_view(row) for row in CatalogService(db).list_items(context.tenant_id)]


@router.post("/catalog-items", operation_id="API-019", response_model=CatalogItemView, status_code=201)
def create_item(
    payload: CatalogItemCreate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> CatalogItemView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-019", key)
    service = CatalogService(db)
    result = IdempotencyService(db).execute(
        "API-019", scope, key, payload.model_dump(), lambda: service.create_item(context, payload)
    )
    return _item_view(result)


@router.patch("/catalog-items/{item_id}", operation_id="API-020", response_model=CatalogItemView)
def update_item(
    item_id: str,
    payload: CatalogItemCreate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> CatalogItemView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-020", key)
    service = CatalogService(db)
    result = IdempotencyService(db).execute(
        "API-020",
        scope,
        key,
        {"item_id": item_id, **payload.model_dump()},
        lambda: service.update_item(context, item_id, payload),
    )
    return _item_view(result)


@router.get("/taxes", operation_id="API-021", response_model=list[TaxView])
def list_taxes(db: Session = Depends(get_db), context=Depends(get_internal_context)) -> list[TaxView]:
    return [_tax_view(row) for row in CatalogService(db).list_taxes(context.tenant_id)]


@router.post("/taxes", operation_id="API-022", response_model=TaxView, status_code=201)
def create_tax(
    payload: TaxCreate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> TaxView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-022", key)
    service = CatalogService(db)
    result = IdempotencyService(db).execute(
        "API-022", scope, key, payload.model_dump(), lambda: service.create_tax(context, payload)
    )
    return TaxView(**result)

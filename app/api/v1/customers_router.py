from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_internal_context
from app.api.schemas.customers import CustomerCreate, CustomerUpdate, CustomerView
from app.api.v1.common import idempotency_scope, require_idempotency_key
from app.application.customer_service import CustomerService
from app.application.idempotency_service import IdempotencyService

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


@router.get("", operation_id="API-012", response_model=list[CustomerView])
def list_customers(db: Session = Depends(get_db), context=Depends(get_internal_context)) -> list[CustomerView]:
    return [CustomerView(**row) for row in CustomerService(db).list(context.tenant_id)]


@router.post("", operation_id="API-013", response_model=CustomerView, status_code=201)
def create_customer(
    payload: CustomerCreate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> CustomerView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-013", key)
    service = CustomerService(db)
    result = IdempotencyService(db).execute(
        "API-013", scope, key, payload.model_dump(), lambda: service.create(context, payload)
    )
    return CustomerView(**result)


@router.get("/{customer_id}", operation_id="API-014", response_model=CustomerView)
def get_customer(
    customer_id: str,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> CustomerView:
    return CustomerView(**CustomerService(db).get(context.tenant_id, customer_id))


@router.patch("/{customer_id}", operation_id="API-015", response_model=CustomerView)
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> CustomerView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-015", key)
    service = CustomerService(db)
    result = IdempotencyService(db).execute(
        "API-015",
        scope,
        key,
        {"customer_id": customer_id, **payload.model_dump()},
        lambda: service.update(context, customer_id, payload),
    )
    return CustomerView(**result)


@router.delete("/{customer_id}", status_code=204)
def delete_customer(
    customer_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> Response:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-016", key)
    service = CustomerService(db)
    IdempotencyService(db).execute(
        "API-016",
        scope,
        key,
        {"customer_id": customer_id},
        lambda: service.delete(context, customer_id) or {"deleted": True},
    )
    return Response(status_code=204)

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_platform_admin
from app.api.schemas.common import IdResponse
from app.api.schemas.tenant import TenantCreate, TenantCreated, TenantStateRequest
from app.api.v1.common import idempotency_scope, require_idempotency_key
from app.application.idempotency_service import IdempotencyService
from app.application.tenant_service import TenantService

router = APIRouter(prefix="/api/v1/platform", tags=["platform"])


@router.post("/tenants", operation_id="API-006", response_model=TenantCreated, status_code=201)
def create_tenant(
    payload: TenantCreate,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    context=Depends(require_platform_admin),
) -> TenantCreated:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-006", key)
    result = IdempotencyService(db).execute(
        "API-006",
        scope,
        key,
        payload.model_dump(),
        lambda: TenantService(db, request.app.state.settings).create_tenant(payload),
    )
    response.headers["Cache-Control"] = "no-store"
    return TenantCreated(
        tenant_id=result["tenant_id"],
        admin_user_id=result["admin_user_id"],
        initial_password=result["password"] if result.get("password") != "***" else None,
    )


@router.patch("/tenants/{tenant_id}/state", operation_id="API-045", response_model=IdResponse)
def set_tenant_state(
    tenant_id: str,
    payload: TenantStateRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_platform_admin),
) -> IdResponse:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-045", key)
    IdempotencyService(db).execute(
        "API-045",
        scope,
        key,
        {"tenant_id": tenant_id, **payload.model_dump()},
        lambda: TenantService(db, request.app.state.settings).set_state(
            tenant_id, payload.active, context.correlation_id
        ),
    )
    return IdResponse(id=tenant_id)

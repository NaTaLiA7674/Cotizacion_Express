from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_db, require_admin, require_tenant_user
from app.api.schemas.tenant import (
    ResetTokenView,
    TenantSettingsUpdate,
    TenantSettingsView,
    UserCreate,
    UserUpdate,
    UserView,
)
from app.api.v1.common import idempotency_scope, require_idempotency_key
from app.application.idempotency_service import IdempotencyService
from app.application.tenant_service import TenantService

router = APIRouter(prefix="/api/v1", tags=["tenant"])


@router.get("/tenant/settings", operation_id="API-007", response_model=TenantSettingsView)
def get_settings_tenant(
    db: Session = Depends(get_db),
    context=Depends(require_tenant_user),
    settings=Depends(get_app_settings),
) -> TenantSettingsView:
    return TenantSettingsView(**TenantService(db, settings).get_settings(context.tenant_id))


@router.patch("/tenant/settings", operation_id="API-008", response_model=TenantSettingsView)
def update_settings(
    payload: TenantSettingsUpdate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> TenantSettingsView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-008", key)
    service = TenantService(db, request.app.state.settings)
    result = IdempotencyService(db).execute(
        "API-008", scope, key, payload.model_dump(), lambda: service.update_settings(context, payload)
    )
    return TenantSettingsView(**result)


@router.get("/users", operation_id="API-009", response_model=list[UserView])
def list_users(
    db: Session = Depends(get_db),
    context=Depends(require_admin),
    settings=Depends(get_app_settings),
) -> list[UserView]:
    rows = TenantService(db, settings).list_users(context.tenant_id)
    return [
        UserView(
            id=row["id"],
            email=row["email"],
            full_name=row["full_name"],
            role=row["role"],
            state=row["state"],
        )
        for row in rows
    ]


@router.post("/users", operation_id="API-010", response_model=UserView, status_code=201)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> UserView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-010", key)
    service = TenantService(db, request.app.state.settings)
    result = IdempotencyService(db).execute(
        "API-010", scope, key, payload.model_dump(), lambda: service.create_user(context, payload)
    )
    return UserView(**result)


@router.patch("/users/{user_id}", operation_id="API-011", response_model=UserView)
def update_user(
    user_id: str,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> UserView:
    key = require_idempotency_key(request)
    scope = idempotency_scope(context, "API-011", key)
    service = TenantService(db, request.app.state.settings)
    result = IdempotencyService(db).execute(
        "API-011",
        scope,
        key,
        {"user_id": user_id, **payload.model_dump(exclude_unset=True)},
        lambda: service.update_user(context, user_id, payload),
    )
    return UserView(**result)


@router.post("/users/{user_id}/password-reset-token", operation_id="API-048", response_model=ResetTokenView)
def issue_reset_token(
    user_id: str,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(require_admin),
) -> ResetTokenView:
    result = TenantService(db, request.app.state.settings).issue_reset_token(
        context, user_id, request.app.state.settings.public_base_url
    )
    return ResetTokenView(**result)

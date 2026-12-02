from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_context, get_db, get_internal_context
from app.api.schemas.auth import (
    ForgotRequest,
    LoginRequest,
    LoginResponse,
    PasswordChangeRequest,
    ResetRequest,
    SessionResponse,
)
from app.api.v1.common import idempotency_scope, require_idempotency_key
from app.application.auth_service import AuthService
from app.application.idempotency_service import IdempotencyService
from app.application.tenant_service import TenantService
from app.settings import Settings

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post("/login", operation_id="API-001", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> JSONResponse:
    settings = get_app_settings(request)
    result = AuthService(db, settings).login(payload.email, payload.password, _client_ip(request))
    body = LoginResponse(
        user_id=result.user_id,
        role=result.role,
        tenant_id=result.tenant_id,
        csrf_token=result.csrf_token,
        must_change_password=result.must_change_password,
    ).model_dump()
    response = JSONResponse(body)
    mini_app_enabled = bool(
        settings.telegram_mini_app_url and settings.public_base_url.startswith("https://")
    )
    secure = settings.public_base_url.startswith("https://")
    same_site = "none" if mini_app_enabled else "lax"
    response.set_cookie("session", result.session_token, httponly=True, samesite=same_site, secure=secure)
    response.set_cookie("csrf", result.csrf_token, httponly=False, samesite=same_site, secure=secure)
    return response


@router.post("/logout", operation_id="API-002", status_code=204)
def logout(
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> Response:
    key = require_idempotency_key(request)
    token = request.cookies.get("session", "")
    scope = idempotency_scope(context, "API-002", key)
    IdempotencyService(db).execute(
        "API-002", scope, key, {"user_id": context.user_id}, lambda: AuthService(db, get_app_settings(request)).logout(token)
    )
    response = Response(status_code=204)
    settings = get_app_settings(request)
    mini_app_enabled = bool(
        settings.telegram_mini_app_url and settings.public_base_url.startswith("https://")
    )
    secure = settings.public_base_url.startswith("https://")
    same_site = "none" if mini_app_enabled else "lax"
    response.delete_cookie("session", samesite=same_site, secure=secure)
    response.delete_cookie("csrf", samesite=same_site, secure=secure)
    return response


@router.post("/password/change", operation_id="API-056", status_code=204)
def change_password(
    payload: PasswordChangeRequest,
    request: Request,
    db: Session = Depends(get_db),
    context=Depends(get_internal_context),
) -> Response:
    AuthService(db, get_app_settings(request)).change_password(
        context,
        payload.current_password,
        payload.new_password,
    )
    return Response(status_code=204)


@router.post("/password/forgot", operation_id="API-003", status_code=202)
def forgot(payload: ForgotRequest) -> Response:
    return Response(status_code=202)


@router.post("/password/reset", operation_id="API-004", status_code=204)
def reset(
    payload: ResetRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> Response:
    TenantService(db, settings).reset_password(payload.token, payload.new_password)
    return Response(status_code=204)


@router.get("/session", operation_id="API-005", response_model=SessionResponse)
def session(
    request: Request,
    context=Depends(get_current_context),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
) -> SessionResponse:
    from sqlalchemy import select

    from app.infrastructure.db import models

    user = db.execute(select(models.users).where(models.users.c.id == context.user_id)).mappings().first()
    return SessionResponse(
        user_id=context.user_id,
        role=context.role,
        tenant_id=context.tenant_id if context.role != "PLATFORM_ADMIN" else None,
        full_name=user["full_name"] if user else "",
        csrf_token=request.cookies.get("csrf", ""),
        must_change_password=bool(user["must_change_password"]) if user else False,
        features={"telegram_enabled": settings.telegram_enabled},
    )

import hmac
from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.application.auth_service import AuthService
from app.application.tenant_context import TenantContext
from app.domain.errors import ForbiddenError, UnauthorizedError
from app.infrastructure.db.session import SessionLocal
from app.settings import Settings, get_settings


def get_app_settings(request: Request) -> Settings:
    return getattr(request.app.state, "settings", get_settings())


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", "unknown")


def get_current_context(request: Request, db: Session = Depends(get_db)) -> TenantContext:
    token = request.cookies.get("session")
    if not token:
        raise UnauthorizedError("Sesión ausente o expirada")
    return AuthService(db, get_app_settings(request)).context(token, get_correlation_id(request))


def get_internal_context(request: Request, db: Session = Depends(get_db)) -> TenantContext:
    context = get_current_context(request, db)
    if request.method in {"POST", "PATCH", "DELETE"}:
        header = request.headers.get("X-CSRF-Token")
        cookie = request.cookies.get("csrf")
        if not header or not cookie or not hmac.compare_digest(header, cookie):
            raise ForbiddenError("CSRF inválido")
    if context.must_change_password and request.url.path not in {
        "/api/v1/auth/password/change",
        "/api/v1/auth/logout",
        "/api/v1/telegram/miniapp/link",
    }:
        raise ForbiddenError("Debes cambiar tu contraseña antes de continuar", code="PASSWORD_CHANGE_REQUIRED")
    return context


def require_admin(context: TenantContext = Depends(get_internal_context)) -> TenantContext:
    if context.role != "BUSINESS_ADMIN":
        raise ForbiddenError("Rol insuficiente")
    return context


def require_tenant_user(context: TenantContext = Depends(get_internal_context)) -> TenantContext:
    if context.role not in {"BUSINESS_ADMIN", "SELLER"}:
        raise ForbiddenError("Rol insuficiente")
    return context


def require_platform_admin(context: TenantContext = Depends(get_internal_context)) -> TenantContext:
    if context.role != "PLATFORM_ADMIN":
        raise ForbiddenError("Rol insuficiente")
    return context

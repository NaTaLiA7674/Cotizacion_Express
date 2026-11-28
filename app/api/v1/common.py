from fastapi import Request

from app.application.tenant_context import TenantContext
from app.domain.errors import ValidationError


def require_idempotency_key(request: Request) -> str:
    value = request.headers.get("Idempotency-Key")
    if not value or len(value) > 200:
        raise ValidationError("Idempotency-Key obligatoria")
    return value


def if_match_version(request: Request) -> int:
    value = request.headers.get("If-Match")
    if not value:
        raise ValidationError("If-Match obligatoria")
    cleaned = value.strip().strip('"')
    try:
        return int(cleaned)
    except ValueError:
        raise ValidationError("If-Match inválida") from None


def idempotency_scope(context: TenantContext, endpoint: str, key: str) -> str:
    return f"{context.tenant_id}:{context.user_id}:{endpoint}:{key}"

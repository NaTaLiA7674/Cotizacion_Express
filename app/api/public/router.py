from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.api.schemas.public import PublicQuoteView, PublicResponseRequest, PublicResponseView
from app.api.v1.common import require_idempotency_key
from app.application.auth_service import ip_bucket
from app.application.idempotency_service import IdempotencyService
from app.application.public_quote_service import PublicQuoteService
from app.domain.token import TokenService
from app.infrastructure.security.rate_limiter import rate_limiter

router = APIRouter(prefix="/public/v1/quotes", tags=["public"])


def _ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


@router.get("/{token}", operation_id="API-041", response_model=PublicQuoteView)
def public_quote(token: str, request: Request, db: Session = Depends(get_db)) -> PublicQuoteView:
    rate_limiter.check("public-read", ip_bucket(_ip(request)), 30, 60)
    return PublicQuoteView(**PublicQuoteService(db).quote(token))


@router.get("/{token}/pdf", operation_id="API-042")
def public_pdf(token: str, request: Request, db: Session = Depends(get_db)) -> Response:
    rate_limiter.check("public-read", ip_bucket(_ip(request)), 30, 60)
    content, number = PublicQuoteService(db).pdf(token)
    return Response(content, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{number}.pdf"'})


@router.post("/{token}/response", operation_id="API-043", response_model=PublicResponseView)
def public_response(
    token: str,
    payload: PublicResponseRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> PublicResponseView:
    rate_limiter.check("public-response", ip_bucket(_ip(request)), 10, 60)
    key = require_idempotency_key(request)
    prefix = TokenService.sha256(token)[:12]
    result = IdempotencyService(db).execute(
        "API-043",
        f"public:{prefix}:{key}",
        key,
        {"type": payload.type, "note": payload.note},
        lambda: PublicQuoteService(db).respond(
            token=token,
            response_type=payload.type,
            note=payload.note,
            occurred_at=None,
            channel="PORTAL",
            idempotency_key=key,
        ),
    )
    return PublicResponseView(**result)

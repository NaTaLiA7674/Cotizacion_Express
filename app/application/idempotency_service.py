import json
import re
from datetime import datetime, timedelta, timezone
from typing import Callable, TypeVar

from sqlalchemy import and_, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.session import utc_now

T = TypeVar("T")
_FORBIDDEN = ("password", "token", "token_hash", "public_url", "session", "csrf", "authorization")


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _filtered(value: dict) -> dict:
    text = _canonical(value)
    for key in _FORBIDDEN:
        text = re.sub(rf'"{key}"\s*:\s*"[^"]*"', f'"{key}":"***"', text, flags=re.IGNORECASE)
    return json.loads(text)


class IdempotencyService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def execute(
        self,
        endpoint: str,
        scope: str,
        idempotency_key: str,
        request: dict,
        handler: Callable[[], T],
    ) -> T:
        key_hash = TokenService.sha256(idempotency_key)
        request_hash = TokenService.sha256(_canonical(request))
        condition = and_(
            models.idempotency_records.c.scope == scope,
            models.idempotency_records.c.idempotency_key == key_hash,
        )
        row = self.db.execute(select(models.idempotency_records).where(condition)).mappings().first()
        if row and row["expires_at"] > utc_now():
            if row["request_hash"] != request_hash:
                raise ValueError("Idempotency-Key reutilizada con otra solicitud")
            return json.loads(row["response_json"])
        if row:
            self.db.execute(delete(models.idempotency_records).where(condition))

        result = handler()
        payload = _filtered(result if isinstance(result, dict) else {"result": result})
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat().replace("+00:00", "Z")
        try:
            self.db.execute(
                models.idempotency_records.insert().values(
                    scope=scope,
                    idempotency_key=key_hash,
                    endpoint=endpoint,
                    request_hash=request_hash,
                    status_code="200",
                    response_json=_canonical(payload),
                    created_at=utc_now(),
                    expires_at=expires_at,
                )
            )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            cached = self.db.execute(select(models.idempotency_records).where(condition)).mappings().first()
            if (
                cached
                and cached["expires_at"] > utc_now()
                and cached["request_hash"] == request_hash
            ):
                return json.loads(cached["response_json"])
            raise ValueError("Idempotency-Key reutilizada con otra solicitud")
        return result

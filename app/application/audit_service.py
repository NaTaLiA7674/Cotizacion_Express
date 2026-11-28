import json
import re
from datetime import datetime, timezone

from app.application.tenant_context import TenantContext
from app.domain.ports import AuditEvent
from app.infrastructure.db.repositories import AuditRepository

_FORBIDDEN = ("password", "password_hash", "token", "token_hash", "csrf", "session", "authorization", "public_url")


def _clean(value: dict | None) -> str | None:
    if value is None:
        return None
    text = json.dumps(value, sort_keys=True, ensure_ascii=False)
    for key in _FORBIDDEN:
        text = re.sub(rf'"{key}"\s*:\s*"[^"]*"', f'"{key}":"***"', text, flags=re.IGNORECASE)
    return text


class AuditService:
    def __init__(self, repository: AuditRepository, correlation_id: str) -> None:
        self.repository = repository
        self.correlation_id = correlation_id

    def record(
        self,
        context: TenantContext,
        action: str,
        entity_type: str,
        entity_id: str,
        before: dict | None = None,
        after: dict | None = None,
    ) -> None:
        event = AuditEvent(
            tenant_id=context.tenant_id,
            actor_id=context.user_id,
            actor_type="USER",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before_json=_clean(before),
            after_json=_clean(after),
            correlation_id=self.correlation_id,
            occurred_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
        self.repository.record(event)

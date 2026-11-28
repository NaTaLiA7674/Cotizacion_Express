# contract-change-telegram-cr012

- Estado: abierto, no bloqueante para frontend (mocks manuales).
- Origen: `docs/plan.md` v0.4 §9.1, `docs/plan_telegram.md` (`CR-012`) vs `docs/architecture/API_CONTRACTS.md`.
- Contradicción: `CR-012` incorpora `API-049` (bind/link de bot), `API-050` (estado de vinculación), `API-051` (envío de cotización por bot) y `API-052` (desvinculación), además del campo `features.telegram_enabled` en `API-005`. `API_CONTRACTS.md` `ARCH-001` no los define y `docs/api/openapi.yaml` aún no existe.
- Resolución temporal: jerarquía de fuentes (`plan_telegram.md` manda en Telegram). El frontend implementa la UI con mocks MSW y `features.telegram_enabled`, sin llamar a APIs de Telegram ni persistir secretos.
- Acción pendiente (backend/G0): añadir los cuatro endpoints y el flag al OpenAPI congelado, con request/response `problem+json`, `Idempotency-Key` y `X-CSRF-Token` donde corresponda; regenerar tipos y mocks con `npm --prefix web run gen:api`.
- Aceptación: `AC-TG-001`…`AC-TG-005` trazados en `docs/plan.md` §9.1.

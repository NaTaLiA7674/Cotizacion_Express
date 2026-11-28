# spec-question-cr012-telegram-priority

- Estado: resuelto por jerarquía de fuentes, queda registrado para auditoría.
- Origen: `docs/spec.md` `SPEC-001 v0.3 FROZEN` §§14-15 y `docs/architecture/` marcan Telegram como P2; `docs/plan.md` v0.4 y `docs/plan_telegram.md` lo promueven a P0/CR-012.
- Decisión aplicada: no modificar `SPEC-001` (FROZEN). En Telegram manda `docs/plan_telegram.md`, según instrucción del usuario y `docs/plan.md` v0.4.
- Impacto frontend: `SendTelegram` y `TelegramLink` se implementan en esta sesión; el cierre real de `TASK-062` queda condicionado a backend/staging real.
- Acción pendiente (dueño de producto): publicar `SPEC-001 v0.4` o ADR de producto que refleje CR-012 sin reescribir la versión congelada.

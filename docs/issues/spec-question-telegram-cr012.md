---
id: SPEC-Q-012
titulo: Telegram P0 versus SPEC/arquitectura P2
estado: ABIERTA
creado: 2026-11-27
owner: backend
decision: Aplicar CR-012; Telegram mínimo entra en P0
---

`SPEC-001 v0.3` y `ARCH-001 v1.0` clasifican Telegram como P2 y `DATA_MODEL.md §12` excluye tablas de Telegram, pero `PLAN-001 v0.4` y `PLAN-001-TELEGRAM` lo elevan a P0 mediante `CR-012`.

Decisión operativa: aplicar `CR-012` sin modificar la SPEC congelada. La arquitectura se cierra en v1.1 con `telegram_*`, canal `TELEGRAM`, API-049…052, `global_discount_bp`, `replacement_skipped_reason`, cross-tenant 404 y rate limit por IP bucket. Pendiente de confirmación formal por Producto.

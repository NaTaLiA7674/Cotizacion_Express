---
id: ADR-013
titulo: Conversión a pedido única e idempotente
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-013: Conversión a pedido única e idempotente

## Contexto
Una cotización aceptada puede convertirse a pedido, pero la SPEC exige que no se genere más de un pedido por versión.

## Drivers
DRV-003 consistencia, DRV-007 trazabilidad, DRV-005 simplicidad.

## Decisión
Crear `orders` con `quote_version_id` **UNIQUE**, `snapshot_json` copiado de la versión aceptada y `order_number` de secuencia independiente. La conversión requiere `Idempotency-Key` y ocurre en una sola transacción con `order_events` y `audit_logs`.

## Alternativas evaluadas
- Pedido calculado en vivo desde cotización: rechazado; la cotización podría cambiar de estado.
- Varios pedidos por versión: rechazado; incumple BR-016.
- Sin snapshot: rechazado; se pierde evidencia de lo aceptado.

## Justificación
La restricción UNIQUE en BD es la última línea de defensa; la idempotencia evita duplicados por reintentos de red.

## Consecuencias
- Positivas: conversión segura y auditada.
- Negativas: no permite reconversión tras cancelar pedido; se resuelve con nueva versión si el negocio lo requiere.

## Riesgos y mitigación
Riesgo: doble POST concurrente. Mitigación: `UNIQUE(quote_version_id)` + idempotencia + `BEGIN IMMEDIATE`.

## Requisitos afectados
RF-016, RF-017, RF-018, RF-022, BR-006, BR-007, BR-016, AC-012, AC-013, AC-017, AC-046.

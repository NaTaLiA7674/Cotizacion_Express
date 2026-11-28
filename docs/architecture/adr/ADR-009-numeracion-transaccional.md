---
id: ADR-009
titulo: Numeración transaccional por tenant y año
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-009: Numeración transaccional por tenant y año

## Contexto
La SPEC exige números secuenciales por empresa/año para cotizaciones y pedidos, sin huecos por fallos de PDF (BR-009, AC-005, AC-012, AC-033).

## Drivers
DRV-002 integridad, DRV-003 consistencia, DRV-007 auditoría.

## Decisión
Mantener `numbering_sequences` con clave `(tenant_id, year, kind)` e incrementar `next_value` con `UPDATE ... SET next_value = next_value + 1` dentro de `BEGIN IMMEDIATE`. El número se asigna solo durante la emisión o conversión, en la misma transacción que PDF/snapshot/pedido.

## Alternativas evaluadas
- `AUTOINCREMENT` de tabla: rechazado; no reinicia por año/tenant y deja huecos.
- UUID como número visible: rechazado; incumple BR-009.
- Secuencia en memoria: rechazada; se pierde al reiniciar.

## Justificación
La transacción garantiza que un rollback devuelva el valor de la secuencia, evitando huecos por errores de render.

## Consecuencias
- Positivas: correlatividad y atomicidad.
- Negativas: escrituras críticas serializadas por tenant/año; aceptable para la carga.

## Riesgos y mitigación
Riesgo: contención. Mitigación: transacciones cortas y índice único por `(tenant_id, year, kind)`.

## Requisitos afectados
RF-008, RF-017, RF-018, BR-009, AC-005, AC-012, AC-033.

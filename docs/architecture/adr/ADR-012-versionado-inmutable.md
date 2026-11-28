---
id: ADR-012
titulo: Versionado e inmutabilidad de snapshots emitidos
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-012: Versionado e inmutabilidad de snapshots emitidos

## Contexto
La SPEC exige historial de versiones, prohibición de editar versiones enviadas y creación de nuevas versiones desde la última snapshot.

## Drivers
DRV-002 integridad, DRV-007 auditoría, DRV-003 consistencia.

## Decisión
Separar `quote_bases` (agrupador; `base_number`/`year` nulos hasta emisión), `quote_versions` (estado, descuento global, condiciones/observaciones y metadatos mutables) y `quote_snapshots` (payload JSON inmutable con SHA-256). Las líneas y documentos de una versión emitida son solo de lectura. Una nueva versión copia el snapshot anterior. Solo la versión anterior reemplazable pasa a `REEMPLAZADA`; `ACEPTADA|CONVERTIDA` se conserva con `replacement_skipped_reason`.

## Alternativas evaluadas
- Sobrescribir la cotización: rechazado; destruye evidencia.
- Solo audit log JSON: rechazado; dificulta reconstruir el PDF y responder.
- Tabla de eventos sin snapshot: rechazado; no permite nueva versión exacta.

## Justificación
La separación permite cambiar estado sin alterar el contenido que vio el cliente, y reconstruir cualquier versión para auditoría o nueva emisión.

## Consecuencias
- Positivas: historial completo y nueva versión determinista.
- Negativas: más tablas y algo de duplicación controlada.

## Riesgos y mitigación
Riesgo: actualización accidental de snapshot. Mitigación: repositorios sin método `update` para tablas inmutables y tests `test_immutable_*`.

## Requisitos afectados
RF-007, RF-008, RF-015, RF-016, RF-021, RF-031, BR-002, BR-003, BR-008, BR-018, BR-019, AC-004, AC-010, AC-011, AC-016, AC-039, CR-001.

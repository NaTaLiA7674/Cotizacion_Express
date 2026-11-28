---
id: ADR-014
titulo: Estrategia de pruebas y trazabilidad AC
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-014: Estrategia de pruebas y trazabilidad AC

## Contexto
La SPEC tiene criterios de aceptación verificables y el workflow exige trazabilidad entre requisitos y entregables.

## Drivers
DRV-006 testabilidad, DRV-002 integridad, DRV-004 seguridad, DRV-007 auditoría.

## Decisión
Estructurar pruebas en cuatro niveles: unitarias de dominio, integración API+DB, seguridad cross-tenant/token/CSRF y PDF. Cada AC P0 tendrá una prueba nombrada `test_acNNN_*` referenciada en `ARCHITECTURE_TRACEABILITY.md`.

## Alternativas evaluadas
- Solo pruebas manuales: rechazada; no defendible ante el workflow.
- Solo E2E: rechazada; lenta y frágil para reglas de cálculo.
- Sin trazabilidad formal: rechazada; incumple RNF-012.

## Justificación
Las reglas de cálculo y estado se prueban mejor en dominio; las garantías de tenant/token requieren integración; el PDF requiere verificación de bytes/hash.

## Consecuencias
- Positivas: fallos localizados, evidencia por AC, ejecución rápida.
- Negativas: requiere disciplina al nombrar y mantener pruebas.

## Riesgos y mitigación
Riesgo: prueba que no cubre realmente el AC. Mitigación: revisión de pares y columna de evidencia en la matriz.

## Requisitos afectados
RNF-012, AC-001–AC-022, AC-027–AC-039, AC-043, AC-046, BR-021.

---
id: ADR-007
titulo: API REST OpenAPI-first con idempotencia y control de versión
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-007: API REST OpenAPI-first con idempotencia y control de versión

## Contexto
Backend y frontend se desarrollarán en paralelo; la SPEC exige transacciones seguras ante reintentos y concurrencia.

## Drivers
DRV-003 consistencia, DRV-006 testabilidad, DRV-009 errores claros.

## Decisión
Definir contratos REST JSON bajo `/api/v1` y `/public/v1`, documentados en `API_CONTRACTS.md` y generados desde FastAPI. Usar `Idempotency-Key` en mutaciones críticas, `If-Match` para optimistic locking y `problem+json` para errores. La tabla `idempotency_records` guarda respuestas filtradas; API-033 y API-048 no son idempotentes porque emiten secretos de un solo uso.

## Alternativas evaluadas
- GraphQL: rechazada; overkill y dificulta idempotencia simple.
- gRPC: rechazada; innecesario para SPA.
- REST sin idempotencia: rechazada; duplicaría emisiones y respuestas.

## Justificación
OpenAPI permite generar tipos de cliente, pruebas de contrato y revisión temprana de endpoints antes de código.

## Consecuencias
- Positivas: contrato único, errores consistentes, reintentos seguros.
- Negativas: requisitos de headers estrictos para el frontend.

## Riesgos y mitigación
Riesgo: divergencia de contratos. Mitigación: generar `docs/api/openapi.yaml` en CI y fallar si hay diff no revisado.

## Requisitos afectados
RF-005–RF-009, RF-011–RF-014, RF-019, RF-020, RF-022, RF-024, RNF-011, RNF-012, AC-004, AC-014, AC-017, AC-020, AC-034, AC-043.

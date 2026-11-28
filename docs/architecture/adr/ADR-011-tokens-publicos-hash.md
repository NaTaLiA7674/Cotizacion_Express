---
id: ADR-011
titulo: Tokens públicos opacos con hash, expiración y revocación
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-011: Tokens públicos opacos con hash, expiración y revocación

## Contexto
El enlace público permite consultar y responder sin autenticación; debe ser seguro ante fuga, expiración y reemplazo de versión.

## Drivers
DRV-004 seguridad del enlace, DRV-001 aislamiento, DRV-009 mensajes neutrales.

## Decisión
Generar tokens con `secrets.token_bytes(32)` en base64url, guardar solo `sha256(token)`, `token_prefix` y `state = DISABLED|ENABLED|REVOKED`, con `expires_at_action = valid_until` y `expires_at_read = valid_until + 30 días` (BR-013/DEC-011, CR-003). API-033 crea/rota y devuelve la URL una sola vez; API-029 solo habilita; no existe recuperación desde hash. Revocar en anulación/reemplazo/rotación y aplicar rate limit por hash+IP bucket.

## Alternativas evaluadas
- JWT público: rechazado; payload interpretable y mayor superficie.
- Token en claro en DB: rechazado; fuga de backup expondría enlaces.
- Sin expiración: rechazado; incumple RF-025.

## Justificación
Un token aleatorio de 256 bits no revela datos y su hash permite búsqueda eficiente sin almacenar el secreto.

## Consecuencias
- Positivas: contención ante fuga, revocación inmediata.
- Negativas: el token completo solo se ve al crear/rotar enlace; si se pierde debe rotarse con auditoría.

## Riesgos y mitigación
Riesgo RISK-007 fuga en logs/referrer. Mitigación: filtro de aplicación, redacción en proxy/Uvicorn access logs, `Referrer-Policy: no-referrer`, error neutral 404.

## Requisitos afectados
RF-009, RF-011, RF-012, RF-013, RF-025, RF-031, RNF-007, RNF-010, BR-005, BR-011, BR-012, BR-013, AC-006, AC-007, AC-008, AC-020, AC-021.

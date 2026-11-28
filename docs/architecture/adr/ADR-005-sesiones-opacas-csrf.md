---
id: ADR-005
titulo: Autenticación con sesiones opacas y CSRF
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-005: Autenticación con sesiones opacas y CSRF

## Contexto
Se requiere login, recuperación de contraseña y cierre de sesión, sin infraestructura de identidad externa y con revocación inmediata.

## Drivers
DRV-004 seguridad del enlace, DRV-005 simplicidad, DRV-009 usabilidad.

## Decisión
Usar **sesiones opacas de 32 bytes** almacenadas como SHA-256 en la tabla `sessions`, cookie `HttpOnly; Secure; SameSite=Lax`, TTL de 8 h, y token CSRF sincronizado enviado en `X-CSRF-Token`. Contraseñas con **Argon2id**.

## Alternativas evaluadas
- JWT en localStorage: rechazada; riesgo XSS y revocación difícil.
- JWT en cookie: rechazada; mayor complejidad de rotación sin beneficio para MVP.
- Basic Auth: rechazada; envío repetido de credenciales.

## Justificación
La sesión en DB permite revocar en logout, cambio de rol o incidencia sin esperar expiración. El token opaco nunca se interpreta en cliente.

## Consecuencias
- Positivas: control total, auditoría clara, sin secretos en JS.
- Negativas: estado en DB y limpieza de sesiones expiradas.

## Riesgos y mitigación
Riesgo: robo de cookie. Mitigación: HTTPS, HttpOnly, SameSite, rotación en reset y filtro de logs.

## Requisitos afectados
RF-001, RF-002, RF-026, RNF-007, RNF-008, RNF-011, AC-021, AC-028, AC-036, BR-001.

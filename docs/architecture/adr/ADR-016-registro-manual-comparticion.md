---
id: ADR-016
titulo: Compartición manual sin proveedores de entrega automática
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-016: Compartición manual sin proveedores de entrega automática

## Contexto
La SPEC `v0.3` excluye Telegram y envío automático de correo del alcance obligatorio. La compartición debe registrar canal, destinatario y observación; la URL pública se entrega al usuario cuando crea/rota el enlace, no al registrar compartición.

## Drivers
DRV-005 simplicidad, DRV-004 seguridad del enlace, DRV-009 claridad, DRV-008 evolutividad.

## Decisión
Implementar `POST /api/v1/quotes/{id}/public-link` para crear/rotar el token y devolver `public_url` una sola vez; `POST /api/v1/quotes/{id}/share` solo habilita el token y **registra** canal, destinatario, observación y fecha. El backend no llama a Telegram ni a un servicio de correo. El modelo guarda `provider_verified = 0`.

## Alternativas evaluadas
- Integrar Telegram en P0: rechazado; explícitamente P2.
- Enviar correo automático: rechazado; explícitamente P2.
- No registrar canal: rechazado; incumple RF-031/AC-009.

## Justificación
La responsabilidad de entrega queda en el usuario, manteniendo el sistema auditable y sin dependencias externas. El registro manual es suficiente para demostrar quién compartió, cuándo y por qué canal.

## Consecuencias
- Positivas: cero credenciales externas, cero costos, cumplimiento de alcance.
- Negativas: no hay confirmación automática de entrega; se documenta como limitación.

## Riesgos y mitigación
Riesgo: el usuario interprete que el sistema envió el enlace. Mitigación: copy de UI “Copiar enlace / registrar compartición” y campo `provider_verified = 0`.

## Requisitos afectados
RF-009, RF-011, RF-012, RF-025, RF-031, RNF-010, BR-005, BR-011, BR-012, BR-018, AC-006, AC-007, AC-020, sección 12.0 P2.

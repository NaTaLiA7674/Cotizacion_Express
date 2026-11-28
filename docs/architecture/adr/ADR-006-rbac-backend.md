---
id: ADR-006
titulo: Autorización RBAC con ownership en backend
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-006: Autorización RBAC con ownership en backend

## Contexto
Existen tres roles: Administrador de Plataforma, Administrador de Empresa y Vendedor. El Vendedor solo puede operar sus cotizaciones; el Admin ve todas las del tenant.

## Drivers
DRV-001 aislamiento, DRV-004 seguridad, DRV-009 errores claros.

## Decisión
Implementar **RBAC en backend** con dependencias FastAPI (`require_role`) y verificación de ownership (`require_owner_or_admin`) en cada caso de uso. La UI oculta botones, pero nunca es la autoridad.

## Alternativas evaluadas
- Autorización solo en frontend: rechazada; bypass trivial.
- ABAC completo: rechazado; excesivo para tres roles.
- Permisos por tenant en JWT: rechazada; se usan sesiones opacas.

## Justificación
La regla de pertenencia (`seller_id`) y la de tenant (`tenant_id`) se validan en el mismo punto donde se ejecuta la transacción.

## Consecuencias
- Positivas: cambios de rol efectivos al siguiente request; auditoría uniforme.
- Negativas: cada endpoint debe declarar explícitamente su política.

## Riesgos y mitigación
Riesgo: endpoint sin dependencia de permisos. Mitigación: test `test_rbac_matrix` y revisión de OpenAPI.

## Requisitos afectados
RF-001, RF-002, RF-003, RF-004, RF-019, RF-022, RF-026, AC-011, AC-012, AC-014, AC-022, AC-027, AC-028, AC-031.

---
id: ADR-004
titulo: Multi-tenancy con esquema compartido y tenant_id obligatorio
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-004: Multi-tenancy con esquema compartido y tenant_id obligatorio

## Contexto
La SPEC exige que cada empresa vea únicamente sus propios datos, con un Administrador de Plataforma que solo crea tenants y primer usuario.

## Drivers
DRV-001 aislamiento de tenants, DRV-005 simplicidad, DRV-007 auditoría.

## Decisión
Implementar **esquema compartido** con columna `tenant_id` obligatoria en todas las tablas de negocio, claves foráneas compuestas `(tenant_id, id)` y repositorios que exigen `tenant_id` en cada consulta.

## Alternativas evaluadas
- Base de datos por tenant: rechazada por complejidad de migraciones y backups.
- Esquema por tenant: rechazada por sobrecarga con 10 tenants y SQLite.
- Filtro global ORM sin `tenant_id` explícito: rechazado por riesgo de omisiones silenciosas.

## Justificación
Es la opción más simple para el volumen previsto y permite detectar errores de aislamiento con pruebas automatizadas por repositorio.

## Consecuencias
- Positivas: una sola migración, un solo backup, modelo simple.
- Negativas: un bug de filtrado puede exponer datos; mitigado con pruebas y tipo de contexto.

## Riesgos y mitigación
Riesgo RISK-008 cross-tenant. Mitigación: no exponer `get(id)` sin tenant, FK compuesta, `test_cross_tenant_*`.

## Requisitos afectados
RF-001, RF-002, RF-003, RF-004, RF-019, RF-025, RF-026, RNF-001, RNF-009, BR-001, BR-022, AC-011, AC-012, AC-022, AC-027, AC-028, AC-030, AC-031, AC-037.

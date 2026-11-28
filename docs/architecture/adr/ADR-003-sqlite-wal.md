---
id: ADR-003
titulo: Base de datos SQLite en modo WAL con ruta a PostgreSQL
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-003: Base de datos SQLite en modo WAL con ruta a PostgreSQL

## Contexto
La carga esperada es pequeña (≈10 tenants, ≈20 usuarios concurrentes). No hay infraestructura de base de datos disponible ni presupuesto para operarla en la entrega académica.

## Drivers
DRV-005 simplicidad operativa, DRV-001 aislamiento, DRV-003 consistencia, DRV-007 recuperación.

## Decisión
Usar **SQLite 3 en modo WAL** con `busy_timeout`, transacciones cortas y `BEGIN IMMEDIATE` para escrituras críticas. El acceso se abstracta mediante SQLAlchemy/Alembic para permitir migración futura a PostgreSQL.

## Alternativas evaluadas
- PostgreSQL: rechazada para MVP por requerir servicio externo; se conserva como ruta de evolución.
- MySQL: rechazada por las mismas razones y menor simplicidad de backup local.
- Archivos JSON: rechazada por falta de restricciones y transacciones.

## Justificación
SQLite cumple la capacidad requerida, simplifica backup (`sqlite3 .backup`) y eliminate dependencias de red. WAL permite lecturas concurrentes durante escrituras cortas.

## Consecuencias
- Positivas: cero infra, despliegue de un archivo, restore simple.
- Negativas: una sola escritora a la vez; no apto para alta escala.

## Riesgos y mitigación
Riesgo RISK-005 `database is locked`. Mitigación: transacciones cortas, índices, reintentos controlados y diseño de repositorios portable.

## Requisitos afectados
RNF-004, RNF-005, RNF-010, RNF-012, AC-004, AC-026, AC-032, AC-034, BR-021.

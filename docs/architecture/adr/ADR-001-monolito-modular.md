---
id: ADR-001
titulo: Selección de monolito modular
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-001: Selección de monolito modular

## Contexto
La entrega debe completarse antes del 03-12-2026 con un equipo académico pequeño, sin infraestructura previa y con reglas de consistencia estrictas entre cotización, versión, PDF y pedido.

## Drivers
DRV-003 consistencia transaccional, DRV-005 viabilidad en plazo, DRV-006 testabilidad, DRV-008 mantenibilidad.

## Decisión
Adoptar un **monolito modular** con módulos `identity`, `tenant`, `catalog`, `customer`, `quoting`, `sharing`, `public_portal`, `order`, `audit` y `reporting`, separados por capas API/application/domain/infrastructure.

## Alternativas evaluadas
- ALT-001 Monolito modular: seleccionada.
- ALT-002 Microservicios por dominio: rechazada por transacciones distribuidas y sobrecarga operativa.
- ALT-003 Hexagonal completa global: rechazada como estilo global; se aplica localmente en cálculo, PDF y notificaciones.
- ALT-004 Serverless/FaaS: rechazada por dependencia de proveedor y cold starts.

## Justificación
Las operaciones críticas (emisión, compartición, respuesta, conversión) requieren una sola transacción. Un monolito permite `BEGIN IMMEDIATE`,rollback atómico y auditoría consistente sin coordinación distribuida. La modularidad conserva opciones de extracción futura.

## Consecuencias
- Positivas: despliegue único, depuración simple, pruebas de integración rápidas.
- Negativas: acoplamiento de despliegue; requiere disciplina de capas para evitar deuda.

## Riesgos y mitigación
Riesgo: crecimiento desordenado de módulos. Mitigación: reglas de importación en `IMPLEMENTATION_GUIDELINES.md` y revisión de PR.

## Requisitos afectados
RF-001–RF-032 (P2 marcado fuera de alcance), RNF-006, RNF-010–RNF-012, BR-021, AC-004, AC-021, AC-028, AC-031, AC-035, AC-036.

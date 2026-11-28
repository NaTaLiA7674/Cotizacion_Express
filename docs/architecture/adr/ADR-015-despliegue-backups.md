---
id: ADR-015
titulo: Despliegue simple con Uvicorn, proxy TLS y backups SQLite
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-015: Despliegue simple con Uvicorn, proxy TLS y backups SQLite

## Contexto
No hay infraestructura de nube definida y la entrega es académica; se necesita un despliegue demostrable y operable por el equipo.

## Drivers
DRV-005 simplicidad, DRV-007 recuperación, DRV-008 mantenibilidad.

## Decisión
Desplegar una sola instancia de Uvicorn detrás de nginx/Caddy para HTTPS, con archivo SQLite en `var/` y backup diario mediante `sqlite3 .backup` a `var/backups/`. Variables de entorno inyectadas por el servidor; sin Kubernetes.

## Alternativas evaluadas
- Kubernetes: rechazada; complejidad incompatible con plazo.
- PaaS con DB administrada: rechazada; dependencia y costo.
- Múltiples réplicas con SQLite: rechazada; un solo escritor.

## Justificación
Una sola unidad simplifica debugging, migraciones y backup. El proxy maneja TLS y cabeceras de seguridad.

## Consecuencias
- Positivas: arranque reproducible, operación clara.
- Negativas: punto único de fallo; asumido por alcance académico.

## Riesgos y mitigación
Riesgo RISK-012 restore incorrecto. Mitigación: simulacro de restore antes de entrega y procedimiento documentado.

## Requisitos afectados
RF-024, RF-029, RNF-005, RNF-008, RNF-009, AC-019, AC-022, AC-026, BR-015, BR-020.

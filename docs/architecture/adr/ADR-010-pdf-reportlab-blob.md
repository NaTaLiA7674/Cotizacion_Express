---
id: ADR-010
titulo: PDF síncrono con ReportLab y almacenamiento BLOB
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-010: PDF síncrono con ReportLab y almacenamiento BLOB

## Contexto
Toda cotización emitida debe tener un PDF oficial con plantilla del tenant, número, condiciones y logo, descargable desde backend y portal público.

## Drivers
DRV-002 integridad, DRV-003 consistencia, DRV-010 PDF determinista, DRV-005 simplicidad.

## Decisión
Generar el PDF de forma **síncrona** con **ReportLab** y almacenar los bytes como BLOB en `quote_documents`, junto con `sha256`, `size_bytes` y `generated_at`.

## Alternativas evaluadas
- WeasyPrint: rechazada; dependencias del sistema (pango/cairo) y despliegue más difícil.
- Fila + worker: rechazada; añade infra y estados intermedios no previstos.
- S3/filesystem: rechazada; inconsistencies entre DB y archivo para MVP.

## Justificación
El BLOB hace que PDF, número y versión sean atómicos; el backup de SQLite incluye el documento. ReportLab es pure Python y usa Helvetica, sin fuentes externas.

## Consecuencias
- Positivas: una sola transacción, restore simple, determinismo.
- Negativas: crecimiento de DB; se mitigará con retención/compresión futura.

## Riesgos y mitigación
Riesgo RISK-009 plantilla inválida. Mitigación: validación de logo y tests de contenido/hash.

## Requisitos afectados
RF-007, RF-008, RF-009, RNF-003, BR-003, BR-009, AC-004, AC-005, AC-033, AC-039.

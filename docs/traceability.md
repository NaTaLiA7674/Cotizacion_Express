# Trazabilidad plan · PLAN-001

- **Spec:** SPEC-001 v0.3 FROZEN
- **Arquitectura:** ARCH-001 v1.0 PROPOSED
- **Plan:** PLAN-001 v0.2 PROPOSED
- **Estado de TEST:** planificado. QA completa resultado real al ejecutar.
- **Estado P0:** no viable en la ventana 27-nov→3-dic; 22.5 h ejecutables frente a 121.5 h optimistas y 164.5 h probables. CAP-001 decide.

## 1. Requisitos funcionales → AC → TASK

| RF | Descripción | AC | TASK | TEST planificado | Estado TEST |
|---|---|---|---|---|---|
| RF-001 | Configuración del tenant | AC-027, AC-039 | TASK-003, TASK-004, TASK-013, TASK-014, TASK-030, TASK-042 | `test_ac027_tenant_config`, `test_ac039_snapshot` | Pendiente |
| RF-002 | Usuarios, autenticación y tenants | AC-028, AC-037 | TASK-001, TASK-006, TASK-007, TASK-030, TASK-041, TASK-042 | `test_ac028_users_tenants`, `test_ac037_permissions` | Pendiente |
| RF-003 | Catálogo | AC-029, AC-039 | TASK-008, TASK-013, TASK-031, TASK-042 | `test_ac029_catalog`, `test_ac039_snapshot` | Pendiente |
| RF-004 | Clientes | AC-030 | TASK-008, TASK-012, TASK-031, TASK-042 | `test_ac030_customers` | Pendiente |
| RF-005 | Constructor | AC-003, AC-038 | TASK-008, TASK-016, TASK-031 | `test_ac003_additional_taxes`, `test_ac038_validation` | Pendiente |
| RF-006 | Cálculo | AC-001, AC-002, AC-003, AC-038 | TASK-008, TASK-009, TASK-010, TASK-016, TASK-031 | `test_ac001_calculation`, `test_ac002_proration`, `test_ac003_additional_taxes`, `test_ac038_validation` | Pendiente |
| RF-007 | Vista previa y documento | AC-004, AC-033, AC-039 | TASK-016, TASK-018, TASK-019, TASK-032 | `test_ac004_emission_pdf`, `test_ac033_pdf`, `test_ac039_snapshot` | Pendiente |
| RF-008 | Numeración | AC-004, AC-005 | TASK-017, TASK-018 | `test_ac004_emission_pdf`, `test_ac005_numbering` | Pendiente |
| RF-009 | Enlace público | AC-020 | TASK-025, TASK-026 | `test_ac020_token` | Pendiente |
| RF-010 | Vinculación Telegram (P2) | AC-023, AC-041 | — | Excluido de entrega 03-12-2026 | Excluido |
| RF-011 | Envío/compartición manual | AC-004, AC-006 | TASK-024, TASK-032 | `test_ac004_emission_pdf`, `test_ac006_states` | Pendiente |
| RF-012 | Evidencia de consulta | AC-007 | TASK-027 | `test_ac007_view_evidence` | Pendiente |
| RF-013 | Respuesta en portal | AC-008 | TASK-011, TASK-025, TASK-027 | `test_ac008_portal_response` | Pendiente |
| RF-014 | Respuesta manual | AC-009 | TASK-011, TASK-028 | `test_ac009_manual_response` | Pendiente |
| RF-015 | Versionado | AC-010 | TASK-011, TASK-021 | `test_ac010_versioning` | Pendiente |
| RF-016 | Vigencia | AC-011 | TASK-011, TASK-023 | `test_ac011_expiration` | Pendiente |
| RF-017 | Conversión a pedido | AC-012 | TASK-025, TASK-028 | `test_ac012_conversion` | Pendiente |
| RF-018 | Pedido y estados | AC-013, AC-046 | TASK-037 | `test_ac013_order_cycle`, `test_ac046_order_transitions` | Condicionado P1 |
| RF-019 | Consulta, búsqueda e historial | AC-014 | TASK-022 | `test_ac014_search_history` | Pendiente |
| RF-020 | Duplicar | AC-015 | TASK-022 | `test_ac015_duplicate` | Pendiente |
| RF-021 | Anulación | AC-016 | TASK-011, TASK-020 | `test_ac016_cancel` | Pendiente |
| RF-022 | Reportes simples | AC-017 | TASK-025, TASK-038 | `test_ac017_counts` | Condicionado P1 |
| RF-023 | Auditoría esencial | AC-018 | TASK-025, TASK-029 | `test_ac018_audit` | Pendiente |
| RF-024 | Retención/eliminación | AC-019, AC-045 | TASK-012, TASK-013 | `test_ac019_soft_delete`; AC-045 excluido | Parcial P0 / P2 excluido |
| RF-025 | Token público | AC-020 | TASK-004, TASK-025, TASK-026 | `test_ac020_token` | Pendiente |
| RF-026 | Seguridad interna | AC-021 | TASK-001, TASK-002, TASK-006, TASK-029, TASK-034, TASK-041, TASK-043 | `test_ac021_security` | Pendiente |
| RF-027 | Privacidad y consentimiento | AC-022, AC-045 | TASK-039 | `test_ac022_privacy_review`; AC-045 excluido | Condicionado P1 / P2 excluido |
| RF-028 | Notificaciones (P2) | AC-025 | — | Excluido de entrega 03-12-2026 | Excluido |
| RF-029 | Respaldo/recuperación | AC-026 | TASK-003, TASK-025, TASK-036, TASK-040, TASK-043 | `test_ac026_restore` | Parcial P0 / evidencia P1 |
| RF-030 | Configuración de notificaciones (P2) | AC-042 | — | Excluido de entrega 03-12-2026 | Excluido |
| RF-031 | Historial de emisión y entrega | AC-004, AC-018 | TASK-024, TASK-029 | `test_ac004_emission_pdf`, `test_ac018_audit` | Pendiente |
| RF-032 | Exportación de reportes (P2) | AC-044 | — | Excluido de entrega 03-12-2026 | Excluido |

## 2. Requisitos no funcionales → AC → TASK

| RNF | Descripción | AC | TASK | TEST planificado | Estado TEST |
|---|---|---|---|---|---|
| RNF-001 | Aislamiento | AC-027, AC-028, AC-031, AC-037 | TASK-003, TASK-005, TASK-007, TASK-034 | `test_ac031_tenant_isolation` | Pendiente |
| RNF-002 | Rendimiento MVP | AC-032 | TASK-035 | `test_ac032_latency` | Pendiente, ejecutado el 2-dic |
| RNF-003 | PDF | AC-004, AC-033 | TASK-018, TASK-019, TASK-036 | `test_ac004_emission_pdf`, `test_ac033_pdf` | Pendiente |
| RNF-004 | Capacidad inicial | AC-034 | TASK-044 | `test_ac034_capacity` | Condicionado P1 |
| RNF-005 | Recuperación | AC-026 | TASK-003, TASK-036, TASK-040, TASK-043 | `test_ac026_restore` | Parcial P0 / evidencia P1 |
| RNF-006 | Idioma y formato | AC-035 | TASK-030, TASK-033 | `test_ac035_i18n` | Condicionado P1 |
| RNF-007 | Token público | AC-020, AC-021 | TASK-006, TASK-025, TASK-026, TASK-036, TASK-043 | `test_ac020_token`, `test_ac021_security` | Pendiente |
| RNF-008 | Auditoría | AC-018 | TASK-023, TASK-025, TASK-029 | `test_ac018_audit` | Pendiente |
| RNF-009 | Privacidad | AC-019, AC-022 | TASK-029, TASK-036, TASK-039 | `test_ac019_soft_delete`, `test_ac022_privacy_review` | Parcial P0 / P1 |
| RNF-010 | Entrega manual | AC-004, AC-006 | TASK-024 | `test_ac004_emission_pdf`, `test_ac006_states` | Pendiente |
| RNF-011 | Usabilidad | AC-021, AC-035 | TASK-002, TASK-030, TASK-033, TASK-041 | `test_ac021_security`, `test_ac035_i18n` | Pendiente / P1 |
| RNF-012 | Consistencia | AC-006, AC-012, AC-043 | TASK-011, TASK-015, TASK-034, TASK-035, TASK-041 | `test_ac006_states`, `test_ac012_conversion`, `test_ac043_concurrency` | Pendiente |

## 3. Reglas de negocio → AC → TASK

| BR | Descripción | AC | TASK | TEST planificado | Estado TEST |
|---|---|---|---|---|---|
| BR-001 | Tenant | AC-027, AC-028, AC-031, AC-037 | TASK-003, TASK-005, TASK-006, TASK-007, TASK-034 | `test_ac031_tenant_isolation` | Pendiente |
| BR-002 | Snapshot | AC-001, AC-004, AC-039 | TASK-009, TASK-014, TASK-018, TASK-019 | `test_ac001_calculation`, `test_ac039_snapshot` | Pendiente |
| BR-003 | Inmutabilidad | AC-004, AC-029, AC-039 | TASK-011, TASK-013, TASK-018, TASK-019 | `test_ac004_emission_pdf`, `test_ac039_snapshot` | Pendiente |
| BR-004 | Cálculo | AC-001, AC-002, AC-038 | TASK-009, TASK-010, TASK-016 | `test_ac001_calculation`, `test_ac002_proration`, `test_ac038_validation` | Pendiente |
| BR-005 | Vista | AC-007 | TASK-027 | `test_ac007_view_evidence` | Pendiente |
| BR-006 | Vigencia | AC-011 | TASK-014, TASK-023 | `test_ac011_expiration` | Pendiente |
| BR-007 | Conversión | AC-012 | TASK-028 | `test_ac012_conversion` | Pendiente |
| BR-008 | Versiones | AC-010 | TASK-011, TASK-021, TASK-038 | `test_ac010_versioning` | Pendiente |
| BR-009 | Numeración | AC-005 | TASK-017, TASK-018 | `test_ac005_numbering` | Pendiente |
| BR-010 | Reportes MVP | AC-017 | TASK-038 | `test_ac017_counts` | Condicionado P1 |
| BR-011 | Respuesta manual | AC-009 | TASK-028 | `test_ac009_manual_response` | Pendiente |
| BR-012 | Canales | AC-004, AC-006 | TASK-024 | `test_ac004_emission_pdf`, `test_ac006_states` | Pendiente |
| BR-013 | Token público | AC-020 | TASK-004, TASK-020, TASK-023, TASK-026, TASK-027, TASK-034, TASK-036, TASK-043 | `test_ac020_token` | Pendiente |
| BR-014 | Baja | AC-019, AC-030 | TASK-012, TASK-013 | `test_ac019_soft_delete`, `test_ac030_customers` | Pendiente |
| BR-015 | Retención | AC-022 | TASK-039 | `test_ac022_privacy_review` | Condicionado P1 |
| BR-016 | Pedido | AC-012, AC-013, AC-046 | TASK-028, TASK-037 | `test_ac012_conversion`, `test_ac013_order_cycle`, `test_ac046_order_transitions` | Pendiente / P1 |
| BR-017 | Impuestos adicionales | AC-001, AC-003 | TASK-009, TASK-016 | `test_ac001_calculation`, `test_ac003_additional_taxes` | Pendiente |
| BR-018 | Reemplazo | AC-010 | TASK-011, TASK-021 | `test_ac010_versioning` | Pendiente |
| BR-019 | Anulación | AC-016 | TASK-011, TASK-020 | `test_ac016_cancel` | Pendiente |
| BR-020 | Auditoría | AC-018 | TASK-029 | `test_ac018_audit` | Pendiente |
| BR-021 | Idempotencia/concurrencia | AC-006, AC-010, AC-012, AC-043 | TASK-011, TASK-015, TASK-021, TASK-028, TASK-034, TASK-041 | `test_ac043_concurrency` | Pendiente |
| BR-022 | Cliente | AC-030 | TASK-012 | `test_ac030_customers` | Pendiente |

## 4. Criterios de aceptación → TASK → TEST

| AC | Prioridad | TASK | TEST planificado | Estado TEST |
|---|---|---|---|---|
| AC-001 | P0 | TASK-009, TASK-016 | `test_ac001_calculation` | Pendiente |
| AC-002 | P0 | TASK-010 | `test_ac002_proration` | Pendiente |
| AC-003 | P0 | TASK-009, TASK-016, TASK-019 | `test_ac003_additional_taxes` | Pendiente |
| AC-004 | P0 | TASK-018, TASK-019, TASK-024 | `test_ac004_emission_pdf` | Pendiente |
| AC-005 | P0 | TASK-017 | `test_ac005_numbering` | Pendiente |
| AC-006 | P0 | TASK-011, TASK-024 | `test_ac006_states` | Pendiente |
| AC-007 | P0/CR-004 | TASK-026, TASK-027 | `test_ac007_view_evidence` | Pendiente |
| AC-008 | P0 | TASK-027 | `test_ac008_portal_response` | Pendiente |
| AC-009 | P0 | TASK-028 | `test_ac009_manual_response` | Pendiente |
| AC-010 | P0 | TASK-021 | `test_ac010_versioning` | Pendiente |
| AC-011 | P0 | TASK-023, TASK-027 | `test_ac011_expiration` | Pendiente |
| AC-012 | P0 | TASK-028 | `test_ac012_conversion` | Pendiente |
| AC-013 | P1 | TASK-037 | `test_ac013_order_cycle` | Condicionado |
| AC-014 | P0 | TASK-022 | `test_ac014_search_history` | Pendiente |
| AC-015 | P0 | TASK-022 | `test_ac015_duplicate` | Pendiente |
| AC-016 | P0 | TASK-020 | `test_ac016_cancel` | Pendiente |
| AC-017 | P1 | TASK-038 | `test_ac017_counts` | Condicionado |
| AC-018 | P0 | TASK-011, TASK-029 | `test_ac018_audit` | Pendiente |
| AC-019 | P0 | TASK-012, TASK-013 | `test_ac019_soft_delete` | Pendiente |
| AC-020 | P0 | TASK-020, TASK-024, TASK-026, TASK-027, TASK-034 | `test_ac020_token` | Pendiente |
| AC-021 | P0 | TASK-002, TASK-006, TASK-029, TASK-034, TASK-041, TASK-043 | `test_ac021_security` | Pendiente |
| AC-022 | P1 | TASK-039 | `test_ac022_privacy_review` | Condicionado |
| AC-023 | P2 | — | Excluido | Excluido |
| AC-024 | P2 | — | Excluido | Excluido |
| AC-025 | P2 | — | Excluido | Excluido |
| AC-026 | P1/gate operativo | TASK-036, TASK-040, TASK-043 | `test_ac026_restore` | Parcial / P1 |
| AC-027 | P0 | TASK-003, TASK-004, TASK-007, TASK-014, TASK-030, TASK-042 | `test_ac027_tenant_config` | Pendiente |
| AC-028 | P0 | TASK-006, TASK-007, TASK-030, TASK-042 | `test_ac028_users_tenants` | Pendiente |
| AC-029 | P0 | TASK-013, TASK-031, TASK-042 | `test_ac029_catalog` | Pendiente |
| AC-030 | P0 | TASK-012, TASK-031, TASK-042 | `test_ac030_customers` | Pendiente |
| AC-031 | P0 | TASK-005, TASK-034 | `test_ac031_tenant_isolation` | Pendiente |
| AC-032 | P0 | TASK-035 | `test_ac032_latency` | Pendiente |
| AC-033 | P0 | TASK-018, TASK-019, TASK-036, TASK-043 | `test_ac033_pdf` | Pendiente |
| AC-034 | P1 | TASK-044 | `test_ac034_capacity` | Condicionado |
| AC-035 | P1 | TASK-033 | `test_ac035_i18n` | Condicionado |
| AC-036 | P1 | TASK-045 | `test_ac036_security_review` | Condicionado |
| AC-037 | P0 | TASK-007, TASK-030, TASK-034 | `test_ac037_permissions` | Pendiente |
| AC-038 | P0 | TASK-009, TASK-010, TASK-016, TASK-031 | `test_ac038_validation` | Pendiente |
| AC-039 | P0 | TASK-003, TASK-014, TASK-018, TASK-019 | `test_ac039_snapshot` | Pendiente |
| AC-040 | P2 | — | Excluido | Excluido |
| AC-041 | P2 | — | Excluido | Excluido |
| AC-042 | P2 | — | Excluido | Excluido |
| AC-043 | P0 | TASK-011, TASK-015, TASK-021, TASK-028, TASK-034, TASK-041 | `test_ac043_concurrency` | Pendiente |
| AC-044 | P2 | — | Excluido | Excluido |
| AC-045 | P2 | — | Excluido | Excluido |
| AC-046 | P1 | TASK-037 | `test_ac046_order_transitions` | Condicionado |

## 5. P2 excluido

`RF-010`, `RF-028`, `RF-030`, `RF-032`; `AC-023`, `AC-024`, `AC-025`, `AC-040`, `AC-041`, `AC-042`, `AC-044`, `AC-045`; Telegram, correo automático, notificaciones configurables, exportación CSV, analítica avanzada, supresión/anonimización automatizada y detección avanzada de bots.

---
document_id: TRACE-ARCH-001
titulo: Trazabilidad de arquitectura — Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
architecture_ref: ARCH-001
version: 1.1
estado: PROPOSED
---

# Trazabilidad de arquitectura — SPEC-001 v0.3

## 0. Changelog v1.1

- CR-012: `RF-010` se implementa en versión mínima sin modificar la SPEC; se traza con CMP-014 y API-049…052.
- Se registra canal `TELEGRAM`, `features.telegram_enabled`, `global_discount_bp` y `replacement_skipped_reason`.
- Cross-tenant se verifica como `404`; rate limit público por bucket de IP.

## 1. Cobertura general

| Familia | IDs | Cobertura |
|---|---|---|
| Requisitos funcionales | RF-001 … RF-032 | 32/32 |
| Requisitos no funcionales | RNF-001 … RNF-012 | 12/12 |
| Reglas de negocio | BR-001 … BR-022 | 22/22 |
| Criterios de aceptación | AC-001 … AC-046 | 46/46, con P2 marcado fuera de alcance salvo Telegram mínimo por CR-012 |

Prioridades según sección 12.0:

- **P0**: AC-001–012, AC-014–016, AC-018–021, AC-027–033, AC-037–039, AC-043.
- **P1**: AC-007, AC-013, AC-017, AC-022, AC-026, AC-034–036, AC-046.
- **P2**: AC-023–025, AC-040–042, AC-044–045.
- AC-007 aparece también en el rango P0 y en P1 → CR-004.
- RF-010 es P2 en la SPEC, pero `PLAN-001 v0.4` lo eleva a P0 mínimo por CR-012 sin modificar `docs/spec.md`.

## 2. Requisitos funcionales

Los IDs `API-xxx` corresponden al catálogo vigente de `API_CONTRACTS.md`.

| RF | Resumen | Prioridad | Componentes | Contrato | Prueba/evidencia |
|---|---|---|---|---|---|
| RF-001 | Configuración del tenant | P0 | CMP-003 | API-007/008 | `test_ac027_tenant_config` |
| RF-002 | Usuarios, autenticación y tenants | P0 | CMP-002/003 | API-001–006, API-045, API-048 | `test_ac028_users_tenants` |
| RF-003 | Catálogo | P0 | CMP-004 | API-016–022 | `test_ac029_catalog` |
| RF-004 | Clientes | P0 | CMP-005 | API-012–015 | `test_ac030_customers` |
| RF-005 | Constructor de cotizaciones | P0 | CMP-006/007 | API-024/026/046 | `test_ac001_calculation` |
| RF-006 | Cálculo y desglose | P0 | CMP-007 | API-024/026/046 | `test_ac002_proration`, `test_ac038_validation` |
| RF-007 | Vista previa y documento oficial | P0 | CMP-006/008 | API-032/046 | `test_ac004_emission_pdf` |
| RF-008 | Numeración por tenant/año | P0 | CMP-006/013 | API-028 | `test_ac005_numbering` |
| RF-009 | Enlace público creado al emitir, habilitado al compartir | P0 | CMP-006/009/010 | API-028/029/033 | `test_ac006_states`, `test_ac020_token` |
| RF-010 | Vinculación Telegram | P2 en SPEC / P0 operativo por CR-012 | CMP-014 | API-049…052 | `FakeTelegram` en CI; `test_api_flow.py` usa override de puerto |
| RF-011 | Compartición manual | P0 | CMP-009 | API-029 | `test_ac006_states` |
| RF-012 | Evidencia de consulta | P1/CR-004 | CMP-010/012 | API-041 | `test_ac007_view_evidence` |
| RF-013 | Respuesta en portal | P0 | CMP-010 | API-043 | `test_ac008_portal_response` |
| RF-014 | Respuesta manual | P0 | CMP-006 | API-034 | `test_ac009_manual_response` |
| RF-015 | Versionado y reemplazo | P0 | CMP-006/009 | API-029/030 | `test_ac010_versioning`, CR-001 |
| RF-016 | Vigencia y vencimiento | P0 | CMP-006/010 | API-028/041 | `test_ac011_expiration` |
| RF-017 | Conversión a pedido | P0 | CMP-011 | API-035 | `test_ac012_conversion` |
| RF-018 | Pedido y estados | P0/P1 | CMP-011 | API-035–038 | `test_ac013_order_cycle`, `test_ac046_order_transitions` |
| RF-019 | Consulta, búsqueda e historial | P0 | CMP-006/012 | API-023/025/031 | `test_ac014_search_history` |
| RF-020 | Duplicar cotización | P0 | CMP-006 | API-040 | `test_ac015_duplicate` |
| RF-021 | Anulación | P0 | CMP-006/009 | API-027 | `test_ac016_cancel` |
| RF-022 | Reportes simples | P1 | CMP-012 | API-039 | `test_ac017_counts` |
| RF-023 | Auditoría esencial | P0 | CMP-012 | API-031/047 | `test_ac018_audit` |
| RF-024 | Retención/eliminación y baja lógica | P0/P2 | CMP-004/005/012 | API-011/013–016/027 | `test_ac019_soft_delete`; P2 automatizado fuera |
| RF-025 | Token público seguro | P0 | CMP-009/010/013 | API-029/033/041–043 | `test_ac020_token`, CR-003 |
| RF-026 | Seguridad interna | P0 | CMP-002/013 | API-001/002/005 + headers | `test_ac021_security`, `test_ac036_security_review` |
| RF-027 | Privacidad y consentimiento | P1/P2 | CMP-012/013 | Proceso manual + API-047 | `test_ac022_privacy_review`; AC-045 P2 |
| RF-028 | Notificaciones | **P2** | No implementado | — | Registrado fuera de alcance |
| RF-029 | Respaldo/recuperación | P0/P1 | CMP-013 | API-044 + procedimiento | `test_ac026_restore` |
| RF-030 | Configuración de notificaciones | **P2** | No implementado | — | Registrado fuera de alcance |
| RF-031 | Historial de emisión y entrega | P0 | CMP-009/012 | API-029/031/047 | `test_ac018_audit` |
| RF-032 | Exportación de reportes | **P2** | No implementado | — | Registrado fuera de alcance (DEC-018) |

## 3. Requisitos no funcionales

| RNF | Resumen | Componentes | Estrategia | Evidencia |
|---|---|---|---|---|
| RNF-001 | Aislamiento por tenant, API, búsqueda, enlace, export/reporte | CMP-001–013 | `tenant_id` obligatorio, repos sin acceso global | `test_ac031_tenant_isolation` |
| RNF-002 | Rendimiento MVP p95 ≤1 s (AC-032 más estricto) | Todos | Diseñar para 500 ms/200 ms | `test_ac032_latency`, CR-002 |
| RNF-003 | PDF ≤10 s con error/reintento sin duplicar | CMP-008 | Render síncrono y transaccional | `test_ac033_pdf` |
| RNF-004 | Capacidad: 10 tenants, 50 usuarios, 20 concurrentes | CMP-013 | WAL, índices, pruebas de carga | `test_ac034_capacity` |
| RNF-005 | Respaldo diario, RPO 24 h, RTO 8 h | CMP-013 | Backup SQLite + simulacro | `test_ac026_restore` |
| RNF-006 | Español, COP, formatos Colombia, textos externalizados | CMP-001, CMP-011 | Claves de i18n | `test_ac035_i18n` |
| RNF-007 | Token 256 bits, hash, URL en API-033, rotación, expiración, rate limit | CMP-009/010/013 | Ver seguridad; redacción en proxy/Uvicorn | `test_ac020_token` |
| RNF-008 | Auditoría append-only, consultable y sin secretos | CMP-012/013 | `audit_logs` + API-047 + filtro logs/idempotencia | `test_ac018_audit`, `test_ac036` |
| RNF-009 | Privacidad, minimización y política manual | CMP-012/013 | Baja lógica y proceso manual | `test_ac022_privacy_review` |
| RNF-010 | Entrega manual sin proveedor externo | CMP-009 | API-033 entrega URL; API-029 solo registra | `test_ac006_states` |
| RNF-011 | Errores claros en español, teclado y contraste | CMP-001, CMP-011 | `problem+json` y UI accesible | `test_ac021_security`, revisión UI |
| RNF-012 | Consistencia ante doble clic/reintento | CMP-006/011/013 | `idempotency_records`, transacciones, sin secretos en caché | `test_ac043_concurrency` |

## 4. Reglas de negocio

| BR | Regla | Implementación | Prueba |
|---|---|---|---|
| BR-001 | Operaciones autenticadas restringidas al tenant; público solo por token | `TenantContext`, token hash | `test_ac031_tenant_isolation` |
| BR-002 | Snapshot de negocio/cliente/valores/fechas | `quote_snapshots.payload_json` | `test_ac039_snapshot` |
| BR-003 | Emitida no se edita; PDF permanece | Repos inmutables + `StateMachine` | `test_ac004_emission_pdf` |
| BR-004 | Cálculo base, descuento global % sobre subtotal neto, excluye adicionales, residuo a mayor base, HALF_UP, sin negativos | `Calculator` | `test_ac001`, `test_ac002`, `test_ac038` |
| BR-005 | Vista básica aproximada; bots no cambian estado; detección avanzada P2 | `view_events.qualified` | `test_ac007_view_evidence` |
| BR-006 | Vigencia 15 días configurables, 23:59:59 Bogotá | `tenant_settings.days_valid` | `test_ac011_expiration` |
| BR-007 | Conversión solo Aceptada, no anulada/reemplazada, habilitada, única | `OrderService` | `test_ac012_conversion` |
| BR-008 | Versiones comparten base/sufijo; reemplazo al compartir nueva | `quote_bases` + `StateMachine` | `test_ac010_versioning`, CR-001 |
| BR-009 | Número base único por tenant/año, no reutilizable | `numbering_sequences` | `test_ac005_numbering` |
| BR-010 | Conteos simples sin duplicar valor vigente; pedido aparte | `MetricsService` | `test_ac017_counts` |
| BR-011 | Respuesta manual con tipo, fecha, canal y motivo | `responses.source=INTERNAL` | `test_ac009_manual_response` |
| BR-012 | Compartir manual enlace/PDF, etiqueta no verificado | `sharing_records` | `test_ac006_states` |
| BR-013 | Token nunca en logs de app/proxy/Uvicorn; inválido no revela; 30 días lectura, acciones hasta vencimiento | `PublicTokenService` + redacción de logs | `test_ac020_token`, CR-003 |
| BR-014 | Baja lógica de clientes/catálogo | `deleted_at` | `test_ac019_soft_delete` |
| BR-015 | Sin plazo legal ficticio; sin eliminación automática | Proceso manual | `test_ac022_privacy_review` |
| BR-016 | Pedido con número/snapshot/estados terminales | `orders`, `order_events` | `test_ac013`, `test_ac046` |
| BR-017 | Adicional gravado/no gravado, máx. un impuesto, sin retenciones | `Calculator`, `quote_additionals` | `test_ac003_additional_taxes` |
| BR-018 | Reemplazo únicamente al registrar compartición | `SharingService` | `test_ac010_versioning`, CR-001 |
| BR-019 | Anulación con motivo, terminal, revoca token, conserva PDF | `StateMachine` | `test_ac016_cancel` |
| BR-020 | Auditoría con actor/tenant/evento/estados/cambios mínimos | `audit_logs` | `test_ac018_audit` |
| BR-021 | Idempotencia/concurrencia sin duplicados ni secretos en caché | `idempotency_records` + UoW | `test_ac043_concurrency` |
| BR-022 | Cliente con nombre obligatorio; identificación opcional única por tenant | `UNIQUE(tenant_id, identification_normalized)` | `test_ac030_customers` |

## 5. Criterios de aceptación

| AC | Prioridad | Cobertura | Prueba |
|---|---|---|---|
| AC-001 | P0 | CMP-007, BR-004 | `test_ac001_calculation` |
| AC-002 | P0 | CMP-007, prorrateo | `test_ac002_proration` |
| AC-003 | P0 | CMP-007, adicionales | `test_ac003_additional_taxes` |
| AC-004 | P0 | CMP-006/008, emisión/PDF | `test_ac004_emission_pdf` |
| AC-005 | P0 | CMP-006/013, numeración | `test_ac005_numbering` |
| AC-006 | P0 | CMP-006, `StateMachine` | `test_ac006_states` |
| AC-007 | P0/P1/CR-004 | CMP-010, vistas | `test_ac007_view_evidence` |
| AC-008 | P0 | CMP-010, portal | `test_ac008_portal_response` |
| AC-009 | P0 | CMP-006, respuesta manual | `test_ac009_manual_response` |
| AC-010 | P0 | CMP-006/009, versionado | `test_ac010_versioning` |
| AC-011 | P0 | CMP-006, vigencia | `test_ac011_expiration` |
| AC-012 | P0 | CMP-011, conversión | `test_ac012_conversion` |
| AC-013 | P1 | CMP-011, ciclo pedido | `test_ac013_order_cycle` |
| AC-014 | P0 | CMP-006/012, búsqueda | `test_ac014_search_history` |
| AC-015 | P0 | CMP-006, duplicar | `test_ac015_duplicate` |
| AC-016 | P0 | CMP-006/009, anular | `test_ac016_cancel` |
| AC-017 | P1 | CMP-012, conteos | `test_ac017_counts` |
| AC-018 | P0 | CMP-012, auditoría | `test_ac018_audit` |
| AC-019 | P0 | CMP-004/005, baja lógica | `test_ac019_soft_delete` |
| AC-020 | P0 | CMP-009/010/013, token | `test_ac020_token` |
| AC-021 | P0 | CMP-002/013, seguridad | `test_ac021_security` |
| AC-022 | P1 | CMP-012/013, privacidad | `test_ac022_privacy_review` |
| AC-023 | **P2** | No implementado | Fuera de alcance |
| AC-024 | **P2** | No implementado | Fuera de alcance |
| AC-025 | **P2** | No implementado | Fuera de alcance |
| AC-026 | P1 | CMP-013, restore | `test_ac026_restore` |
| AC-027 | P0 | CMP-003, configuración | `test_ac027_tenant_config` |
| AC-028 | P0 | CMP-002, usuarios/tenants | `test_ac028_users_tenants` |
| AC-029 | P0 | CMP-004, catálogo | `test_ac029_catalog` |
| AC-030 | P0 | CMP-005, clientes | `test_ac030_customers` |
| AC-031 | P0 | CMP-001–013, aislamiento | `test_ac031_tenant_isolation` |
| AC-032 | P0 | CMP-007/013, latencia | `test_ac032_latency`, CR-002 |
| AC-033 | P0 | CMP-008, PDF | `test_ac033_pdf` |
| AC-034 | P1 | CMP-013, carga | `test_ac034_capacity` |
| AC-035 | P1 | CMP-001/011, i18n | `test_ac035_i18n` |
| AC-036 | P1 | CMP-002/009/012/013, seguridad/config | `test_ac036_security_review` |
| AC-037 | P0 | CMP-002, matriz permisos | `test_ac037_permissions` |
| AC-038 | P0 | CMP-006/007, validación | `test_ac038_validation` |
| AC-039 | P0 | CMP-006/008, snapshot | `test_ac039_snapshot` |
| AC-040 | **P2** | No implementado | Fuera de alcance |
| AC-041 | **P2** | No implementado | Fuera de alcance |
| AC-042 | **P2** | No implementado | Fuera de alcance |
| AC-043 | P0 | CMP-006/011/013, idempotencia | `test_ac043_concurrency` |
| AC-044 | **P2** | No implementado | Fuera de alcance |
| AC-045 | **P2** | No implementado (proceso manual documentado) | Fuera de alcance |
| AC-046 | P1 | CMP-011, transiciones pedido | `test_ac046_order_transitions` |

## 6. Flujos críticos

| Flujo | Requisitos | Componentes | API | Transacción |
|---|---|---|---|---|
| Alta tenant y primer Admin | RF-001/002, AC-027/028 | CMP-002/003 | API-006, API-048, API-001 | Una + reset manual |
| Activación/desactivación de tenant | RF-002, CL-016 | CMP-002/003 | API-045 | Una |
| Catálogo y clientes | RF-003/004, AC-029/030 | CMP-004/005 | API-012–022 | Una por mutación |
| Constructor/cálculo/preview | RF-005/006/007, AC-001/002/003/038 | CMP-004–008 | API-024/026/046 | Una |
| Emisión | RF-007/008, AC-004/005/033 | CMP-006/008 | API-028/032 | Una |
| Enlace y compartición | RF-009/011/031, AC-006/020 | CMP-009 | API-033, API-029 | API-033 sin idempotencia; API-029 una |
| Portal/respuesta | RF-012/013, AC-007/008 | CMP-010 | API-041–043 | Una |
| Respuesta manual | RF-014, AC-009 | CMP-006 | API-034 | Una |
| Versión/anulación | RF-015/016/021, AC-010/011/016 | CMP-006/009 | API-030/029/027 | Una |
| Pedido | RF-017/018, AC-012/013/046 | CMP-011 | API-035–038 | Una |
| Consulta/auditoría/conteos | RF-019/022/023/031, AC-014/017/018 | CMP-012 | API-023/025/031/039/047 | Lectura |
| Duplicado | RF-020, AC-015 | CMP-006 | API-040 | Una |

## 7. Change Requests

| CR | Conflicto | Regla provisional |
|---|---|---|
| CR-001 | DEC-015 vs RF-015/BR-008/BR-018/AC-010 | Reemplazo al registrar compartición (`Enviada`) |
| CR-002 | RNF-002 vs AC-032 | 500 ms / 200 ms |
| CR-003 | RF-025 vs BR-013/DEC-011 | 30 días lectura, acciones hasta vencimiento |
| CR-004 | AC-007 en P0 y P1 | Vista básica implementada, sin bloquear P0 |

## 8. Declaración

La arquitectura cubre todos los RF/RNF/BR y todos los AC de `SPEC-001 v0.3 FROZEN`. Los AC P2 están registrados pero excluidos por decisión de alcance. Los IDs de API de esta matriz se reconstruyeron desde el catálogo vigente de `API_CONTRACTS.md`; la matriz anterior tenía desalineaciones. No se modificó la SPEC; las inconsistencias se proponen como CR.

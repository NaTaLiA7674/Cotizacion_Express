---
id: ARCH-001
titulo: Architecture Package — Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
version: 1.1
status: PROPOSED
fecha: 2026-11-27
---

# Architecture Package: Cotización Express

- **ID:** ARCH-001
- **Spec Ref:** SPEC-001 v0.3 FROZEN
- **Versión:** 1.1
- **Estado:** PROPOSED
- **Entregable detallado:** `docs/architecture/ARCHITECTURE.md`

## 0. Changelog v1.1

- CR-012: Telegram mínimo entra en P0 operativo sin modificar `SPEC-001 v0.3 FROZEN`.
- Se incorporan `telegram_*`, canal `TELEGRAM`, API-049…052, `features.telegram_enabled`, `global_discount_bp` y `replacement_skipped_reason`.
- Cross-tenant se responde con `404`; rate limit público por bucket de IP.
- No se cambian las decisiones P0/P1/P2 de la SPEC; correo, CSV y notificaciones configurables siguen excluidos.

## 1. Drivers

- DRV-001: Aislamiento de tenants (RF-001/002/003/004/019/025/026, RNF-001, BR-001, AC-027–031, AC-037).
- DRV-002: Integridad de cálculo, snapshot y numeración (RF-005–008/015/020/021, BR-002/003/004/008/009/017/018/019, AC-001–005/010/015/016/038/039).
- DRV-003: Consistencia e idempotencia (RF-013/014/016/017/018/024/025, BR-006/007/016/019/021, RNF-012, AC-009/012/013/016/020/043/046).
- DRV-004: Seguridad de sesión y enlace público (RF-009/011/012/026/027, RNF-007/009, BR-005/011/012/013, AC-006/007/008/020/021/022/036).
- DRV-005: Viabilidad en plazo y simplicidad (sección 1.3, DEC-020; P0 antes que P1/P2).
- DRV-006: Testabilidad y verificabilidad (RNF-012, AC-014/032/034/037/043).
- DRV-007: Auditoría, privacidad y recuperación (RF-023/024/027/029/031, RNF-005/008/009, BR-015/020, AC-018/019/022/026).
- DRV-008: Mantenibilidad y modularidad (RNF-006/012, DEC-001/002).
- DRV-009: Usabilidad y mensajes de error (RNF-011, AC-035/036).
- DRV-010: PDF determinista y oficial (RF-007/008/009, RNF-003, BR-003/009, AC-004/005/033/039).

**Reglas críticas consideradas:** BR-001–BR-022, con énfasis en BR-002/003/004/008/009/017/018/019/020/021/022.

## 2. Restricciones

- CON-001: entrega antes del 03-12-2026. Impacto: P0 primero; P1 solo si no bloquea; P2 fuera de alcance.
- CON-002: SPEC `v0.3 FROZEN`. Impacto: no se cambian reglas sin Change Request.
- CON-003: COP, 2 decimales, `America/Bogota`, español. Impacto: no i18n real ni multimoneda.
- CON-004: sin infra externa obligatoria. Impacto: SQLite WAL y PDF en BLOB; refuerza DRV-005.
- CON-005: sin correo automático ni notificaciones configurables en P0; exportación CSV es P2. Impacto: compartición manual registrada y sin endpoints de exportación. Telegram mínimo se incluye por CR-012 con bot de plataforma y `FakeTelegram` en pruebas.
- CON-006: HTTPS y secretos fuera de logs/código. Impacto: sesiones opacas, tokens con hash y headers de seguridad.
- CON-007: ratificación legal pendiente. Impacto: no declarar cumplimiento legal.
- CON-008: equipo académico pequeño. Impacto: sin Kubernetes, colas ni microservicios.

## 3. Atributos de calidad

| Atributo de calidad | Criterio operativo | Driver relacionado |
| :--- | :--- | :--- |
| Aislamiento | Ninguna consulta sin `tenant_id` | DRV-001 |
| Integridad funcional | Snapshot inmutable y total exacto | DRV-002 |
| Consistencia | Una transacción por operación crítica | DRV-003 |
| Seguridad | Token hash, CSRF, RBAC, rate limit | DRV-004 |
| Simplicidad operativa | Un backend, un archivo DB, un deploy | DRV-005 |
| Testabilidad | AC → prueba nombrada `test_acNNN_*` | DRV-006 |
| Recuperabilidad | Backup diario y restore verificable | DRV-007 |
| Mantenibilidad | Capas y módulos con dependencias controladas | DRV-008 |
| Usabilidad | `problem+json` con `title/detail/field_errors` | DRV-009 |
| Determinismo PDF | Misma snapshot produce mismo contenido | DRV-010 |

## 4. Alternativas

- ALT-001: Monolito modular + capas. **Seleccionada**.
- ALT-002: Microservicios por dominio. Descartada: transacciones distribuidas y sobrecarga operativa.
- ALT-003: Hexagonal completa global. Descartada como estilo global; se aplica localmente en cálculo, PDF y notificaciones.
- ALT-004: Serverless/FaaS. Descartada: dependencia de proveedor, cold starts y debugging costoso.

## 5. Matriz de decisión

| Criterio | Peso | ALT-001 | ALT-002 | ALT-003 | ALT-004 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Simplicidad | 0.25 | 5 | 2 | 3 | 3 |
| Consistencia transaccional | 0.25 | 5 | 2 | 4 | 2 |
| Seguridad/aislamiento | 0.20 | 4 | 4 | 4 | 4 |
| Testabilidad | 0.15 | 5 | 3 | 5 | 3 |
| Evolutividad | 0.15 | 4 | 5 | 4 | 4 |
| **Total** | **1.0** | **4.65** | **3.00** | **3.90** | **3.10** |

**Cierre de observaciones de revisión:** (1) pesos: se cierran con trazabilidad a DRVs y análisis de sensibilidad; la evidencia empírica de AC-032/AC-034 se capturará en staging durante implementación y solo recalibrará la matriz si supera umbrales. (2) hexagonal local: se aplica de forma explícita en `CalculationPort`, `PdfPort`, `TokenGeneratorPort` y `RateLimitPort`; no en notificaciones porque son P2. (3) escalado: los disparadores y estimaciones preliminares están en la sección 17.

**Metodología de la matriz (revisión humana resuelta):** los pesos se derivan de los drivers: simplicidad y consistencia 0.25 cada uno por DRV-003/005; seguridad 0.20 por DRV-001/004; testabilidad 0.15 por DRV-006; evolutividad 0.15 por DRV-008. Escala: 1 = deficiente, 3 = aceptable, 5 = óptimo. No se presenta como medición empírica: se apoya en evidencia estructural (`CON-004`/`CON-008`, un solo proceso y un archivo DB; `BR-021`/`RNF-012`, operaciones críticas; `AC-032`/`AC-034`, criterios de salida de latencia y carga). Se realizó análisis de sensibilidad con perturbaciones de ±0.05 por peso: ALT-001 permanece primero; supera a ALT-003 por simplicidad/consistencia y solo perdería frente a ALT-002 si evolutividad superase 0.5, fuera del contexto P0. Por tanto no se requiere consenso adicional ni benchmark para cerrar este criterio; la aprobación final del paquete sigue siendo gate humano. Antes de cerrar el plan se registrarán estimaciones de esfuerzo y mediciones de AC-032/AC-034; si cambian, se recalibrará la matriz.

## 6. Arquitectura recomendada

Monolito modular Python/FastAPI con capas `api → application → domain → infrastructure`, frontend React SPA separado, SQLite WAL, motor de cálculo con `Decimal`, PDF con ReportLab y sesiones/tokens con hash. Sin colas ni proveedores externos en P0.

## 7. Diagrama conceptual

Ver `docs/architecture/diagrams/context.mmd`, `containers.mmd`, `er.mmd` y `components.mmd`.

## 8. Componentes

- CMP-001: `api` — routers FastAPI, errores `problem+json`.
- CMP-002: `identity` — login, sesiones, recuperación, RBAC.
- CMP-003: `tenant` — alta de tenant, configuración y branding.
- CMP-004: `catalog` — categorías, productos/servicios e impuestos.
- CMP-005: `customer` — clientes por tenant y baja lógica.
- CMP-006: `quoting` — borradores, versiones, estados y emisión.
- CMP-007: `calculation` — motor decimal y prorrateo.
- CMP-008: `pdf` — render síncrono y hash del PDF.
- CMP-009: `sharing` — creación/rotación de token, URL de un solo uso, activación y revocación.
- CMP-010: `public_portal` — consulta y respuesta anónima.
- CMP-011: `order` — conversión única e historial de pedido.
- CMP-012: `audit_reporting` — eventos, timeline, auditoría consultable y conteos simples.
- CMP-013: `infra` — DB, idempotencia, intentos de login, migraciones, settings, redacción de logs, rate limit y backup.
- CMP-014: `telegram` — vinculación, envío y respuestas por bot con `TelegramPort` y `FakeTelegram` (CR-012).

## 9. Integraciones

- Navegador del cliente mediante URL pública con token.
- Proxy TLS nginx/Caddy para HTTPS y cabeceras de seguridad.
- SQLite local para datos y PDF BLOB.
- Backup `sqlite3 .backup` a directorio local y copia externa cifrada manual.
- Se integra Telegram mínimo sobre `httpx` ya incluido (CR-012); no se integran correo automático, S3, Redis ni colas en P0.

## 10. ADR

- ADR-001: Selección de monolito modular.
- ADR-002: Stack backend Python con FastAPI.
- ADR-003: Base de datos SQLite en modo WAL con ruta a PostgreSQL.
- ADR-004: Multi-tenancy con esquema compartido y `tenant_id`.
- ADR-005: Autenticación con sesiones opacas y CSRF.
- ADR-006: Autorización RBAC con ownership en backend.
- ADR-007: API REST OpenAPI-first con idempotencia y control de versión.
- ADR-008: Cálculo monetario con `Decimal` y centavos enteros.
- ADR-009: Numeración transaccional por tenant y año.
- ADR-010: PDF síncrono con ReportLab y almacenamiento BLOB.
- ADR-011: Tokens públicos opacos con hash, expiración y revocación.
- ADR-012: Versionado e inmutabilidad de snapshots emitidos.
- ADR-013: Conversión a pedido única e idempotente.
- ADR-014: Estrategia de pruebas y trazabilidad AC.
- ADR-015: Despliegue simple con Uvicorn, proxy TLS y backups SQLite.
- ADR-016: Compartición manual sin proveedores de entrega automática.

Todos los ADR están en `docs/architecture/adr/` con estado `Propuesta`. Los ADR de implementación `ADR-012`…`ADR-015` y `ADR-017` están en `docs/adr/` y registran `httpx`/`FakeTelegram`, `reportlab`, `PyYAML`, `argon2-cffi` y `pydantic-settings`.

## 11. Decisiones de diseño

- `tenant_id` obligatorio en todas las tablas de negocio; repositorios sin `get(id)` global.
- Dinero en centavos enteros; porcentajes en basis points; API expone strings.
- Borrador mutable con descuento global/condiciones/observaciones; snapshot inmutable por versión solo al emitir; numeración nula hasta emisión.
- Numeración y PDF se generan en la misma transacción; rollback elimina huecos.
- Token público de 256 bits almacenado como SHA-256; URL solo en API-033, API-029 solo habilita, rotación con auditoría; lectura 30 días tras vencimiento, acciones solo hasta vencimiento.
- Login con email global único; tablas `idempotency_records` y `login_attempts`; idempotencia sin secretos en caché.
- Conversión a pedido con `UNIQUE(quote_version_id)` e idempotencia.
- P2 explícitamente excluido del código y del camino crítico.

## 12. Patrones y justificación

| Patrón | Uso | Justificación |
| :--- | :--- | :--- |
| Modular Monolith | Organización general | Consistencia local y despliegue simple (DRV-003/005) |
| Layered Architecture | API/Application/Domain/Infrastructure | Evita que FastAPI/SQLAlchemy contaminen reglas (DRV-008) |
| Ports and Adapters local | `CalculationPort`, `PdfPort`, `RateLimitPort` | Pruebas deterministas sin librerías externas (DRV-006/010) |
| Repository con tenant | Acceso a datos | Aislamiento explícito y migración futura (DRV-001) |
| Strategy | Reglas de cálculo/impuesto | Variabilidad sin condicionales dispersos (BR-004/017) |
| Unit of Work | Una transacción por caso de uso | Idempotencia y auditoría consistentes (BR-021) |
| State Machine | Transiciones de cotización/pedido | Impide estados inválidos (AC-010/017) |

## 13. Riesgos

- RISK-001: contradicción de reemplazo de versión → regla dominante `ENVIADA` + CR-001.
- RISK-002: SQLite con escrituras concurrentes → WAL, transacciones cortas, ruta a PostgreSQL; evidencia en AC-034 con 20 concurrentes.
- RISK-003: PDF/plantilla inválida → validación de logo, Helvetica y tests de contenido.
- RISK-004: fuga de token → hash, no-referrer, filtro de aplicación y redacción en proxy/Uvicorn access logs.
- RISK-005: filtrado a P2 → checklist de release y revisión de PR.
- RISK-006: latencia no medida → plan de medición en staging con umbral AC-032 (p95 ≤500 ms, cálculo ≤200 ms); no afirmar resultados hasta medir.
- RISK-007: ratificación legal pendiente → lenguaje técnico, no legal.
- RISK-008: pérdida del enlace → rotación auditada en API-033, sin reconstrucción desde hash.
- RISK-009: login ambiguo → email global único y sin campo tenant.
- RISK-010: campos de SPEC sin persistir → unidad, condiciones/observaciones, dirección/contacto y motivo de cancelación incluidos en modelo/snapshot.

Registro completo: `docs/architecture/ARCHITECTURE_RISKS.md`.

## 14. Supuestos

- Equipo pequeño con acceso a Python y React; sin SLA de producción.
- Carga dentro de lo especificado: ≈10 tenants y ≈20 usuarios concurrentes.
- Product Owner confirmará las CR antes de cerrar el plan.
- No se dispone de servicio de correo en P0 y no se requiere; Telegram usa un bot central de plataforma configurado por entorno.
- El despliegue se hace en un único VM/container con HTTPS administrado por proxy.

## 15. Preguntas abiertas

- CR-001: ¿reemplazo de versión al emitir (DEC-015) o al registrar compartición (RF-015/BR-008/BR-018/AC-010)?
- CR-002: objetivo de latencia RNF-002 ≤1 s vs AC-032 p95 ≤500 ms y cálculo ≤200 ms.
- CR-003: lectura pública 24 h (RF-025 propuesta) vs 30 días (BR-013/DEC-011).
- CR-004: AC-007 aparece en P0 (`AC-001`–`012`) y en P1; ¿vista básica incluida o solo P1?

Cerrado sin CR: justificación de pesos de la matriz y sensibilidad (sección 5); no requiere decisión externa adicional para la revisión arquitectónica.

No se cambió la SPEC; las reglas provisionales están documentadas en `ARCHITECTURE.md`.

## 16. Trazabilidad

| Requisito | Driver | ADR | Componentes |
| :--- | :--- | :--- | :--- |
| RF-001 | DRV-001 | ADR-004, ADR-005 | CMP-002, CMP-003, CMP-013 |
| RF-002 | DRV-001 | ADR-005, ADR-006 | CMP-002 |
| RF-003 | DRV-001 | ADR-004 | CMP-004, CMP-013 |
| RF-004 | DRV-001 | ADR-004 | CMP-005, CMP-013 |
| RF-005 | DRV-002 | ADR-008 | CMP-006, CMP-007 |
| RF-006 | DRV-002 | ADR-008 | CMP-007 |
| RF-007 | DRV-010 | ADR-010 | CMP-006, CMP-008 |
| RF-008 | DRV-010 | ADR-009 | CMP-006, CMP-013 |
| RF-009 | DRV-004 | ADR-011, ADR-016 | CMP-006, CMP-009 |
| RF-010 | DRV-005 | No implementado | — (P2) |
| RF-011 | DRV-004 | ADR-016 | CMP-009 |
| RF-012 | DRV-004 | ADR-011, ADR-014 | CMP-010, CMP-012 |
| RF-013 | DRV-003 | ADR-007 | CMP-010 |
| RF-014 | DRV-003 | ADR-007, ADR-016 | CMP-006, CMP-012 |
| RF-015 | DRV-002 | ADR-012, CR-001 | CMP-006, CMP-009 |
| RF-016 | DRV-003 | ADR-012 | CMP-006, CMP-010 |
| RF-017 | DRV-003 | ADR-013 | CMP-011 |
| RF-018 | DRV-003 | ADR-013 | CMP-011 |
| RF-019 | DRV-001 | ADR-007 | CMP-006, CMP-012 |
| RF-020 | DRV-002 | ADR-007, ADR-012 | CMP-006 |
| RF-021 | DRV-002 | ADR-011, ADR-012 | CMP-006, CMP-009 |
| RF-022 | DRV-006 | ADR-014 | CMP-012 |
| RF-023 | DRV-007 | ADR-014 | CMP-012, CMP-013 |
| RF-024 | DRV-007 | ADR-004, ADR-014 | CMP-004, CMP-005, CMP-012 |
| RF-025 | DRV-004 | ADR-011 | CMP-009, CMP-010, CMP-013 |
| RF-026 | DRV-004 | ADR-005, ADR-006 | CMP-002, CMP-013 |
| RF-027 | DRV-007 | ADR-014 | CMP-012, CMP-013 |
| RF-028 | DRV-005 | No implementado | — (P2) |
| RF-029 | DRV-007 | ADR-015 | CMP-013 |
| RF-030 | DRV-005 | No implementado | — (P2) |
| RF-031 | DRV-007 | ADR-016 | CMP-009, CMP-012 |
| RF-032 | DRV-005 | No implementado | — (P2) |
| RNF-001 | DRV-001 | ADR-004 | CMP-002–CMP-013 |
| RNF-002 | DRV-006 | ADR-007, CR-002 | Todos |
| RNF-003 | DRV-010 | ADR-010 | CMP-008 |
| RNF-004 | DRV-005 | ADR-003 | CMP-013 |
| RNF-005 | DRV-007 | ADR-015 | CMP-013 |
| RNF-006 | DRV-008 | ADR-001, ADR-002 | Todos |
| RNF-007 | DRV-004 | ADR-005, ADR-011 | CMP-002, CMP-009, CMP-010 |
| RNF-008 | DRV-007 | ADR-014, ADR-015 | CMP-012, CMP-013 |
| RNF-009 | DRV-007 | ADR-004, ADR-015 | CMP-012, CMP-013 |
| RNF-010 | DRV-004 | ADR-016 | CMP-009 |
| RNF-011 | DRV-009 | ADR-002, ADR-007 | CMP-001 |
| RNF-012 | DRV-003 | ADR-007, ADR-014 | CMP-006, CMP-011, CMP-013 |

Matriz completa AC/BR: `docs/architecture/ARCHITECTURE_TRACEABILITY.md`.

## 17. Escalabilidad

- ESC-001: optimizar índices y consultas antes de cualquier cambio de motor. Disparador: p95 >500 ms o cálculo >200 ms en medición AC-032/034. Estimación preliminar: 0.5–1 día.
- ESC-002: particionamiento lógico por `tenant_id` sigue siendo suficiente para la carga prevista. Disparador: >10 tenants o >20 usuarios concurrentes sostenidos. Estimación preliminar: 1 día de índices/pruebas.
- ESC-003: si se supera la capacidad, migrar a PostgreSQL conservando repositorios y dominio. Disparador: WAL con `database is locked` recurrente o DB >2 GB. Estimación preliminar: 5–8 días.
- ESC-004: extraer primero PDF a servicio independiente, nunca el núcleo transaccional de cotización. Disparador: render p95 >10 s o crecimiento de BLOB que afecte backup. Estimación preliminar: 3–5 días. Notificaciones no se extraen: son P2.

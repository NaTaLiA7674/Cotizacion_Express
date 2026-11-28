---
id: PLAN-001-BACKEND
derivado_de: PLAN-001 v0.4
status: PROPOSED
---

# Paquete de arranque — Backend (Cotización Express, MVP 3-dic-2026)

> Este archivo es un extracto de `plan.md` v0.3 para el equipo de **backend**. Si hay conflicto, manda `plan.md`.

## Prompt de arranque (copiar al agente)

Eres el agente de **backend** del proyecto Cotización Express. Entrega: **jueves 3-dic-2026**; congelación de funcionalidades: **miércoles 2-dic EOD**. Fuentes de verdad: `docs/spec.md` (SPEC-001 v0.3 FROZEN), `docs/architecture/` (ARCH-001) y este plan. Trabaja **tu cola de carril en orden** (sección «Colas»), una rama y un PR por tarea (`task/TASK-0NN-slug`), con CI verde y la prueba que referencia el AC. No añadas funcionalidad P2 ni cambies la SPEC/arquitectura (excepción aprobada: **CR-012, Telegram es P0**; lee `plan_telegram.md`): si ves una contradicción, abre un issue `contract-change` o `spec-question` y sigue con la siguiente tarea. Al cerrar cada tarea y a las 18:00 anexa a `docs/status.md`: tareas cerradas, h-eq cerradas, bloqueos y cambios de contrato.

## Reglas clave
- **Orden de arranque:** `TASK-002` (scaffold + puertos) → `TASK-001` (contrato C0, congelado en G0) → resto. `TASK-004` cierra antes de `TASK-003`.
- Dinero con `Decimal`/centavos enteros, HALF_UP; API con strings; sin `float`.
- `tenant_id` obligatorio; repositorios con firma `get(tenant_id, id)`; recurso ajeno → 404.
- Token público: 256 bits, solo hash en BD, URL solo en API-033, jamás en logs/idempotencia/auditoría.
- Solo BE-1 crea migraciones; la 0001 trae todas las tablas.
- Cada endpoint se implementa reemplazando el stub 501 de TASK-001; no cambies esquemas sin PR `contract-change`.
- Las reglas CR-001…005 viven en **un único punto de decisión** del código.
- **Telegram es P0 (CR-012):** sigue `plan_telegram.md`. El contrato incluye API-049…052 desde C0; migración 0001 con las tablas `telegram_*`; `TelegramPort` + `FakeTelegram` en CI (nunca llamar a `api.telegram.org` en pruebas); token del bot solo por entorno y redactado en logs; la respuesta del cliente pasa por `PublicQuoteService.respond` (un solo camino con el portal).

## Calendario y gates

| Gate | Fecha límite | Contenido (tareas) | Qué se demuestra |
|---|---|---|---|
| G0 | vie 27-nov EOD | TASK-001, TASK-002, TASK-003, TASK-004, TASK-005, TASK-008, TASK-009, TASK-025, TASK-041, TASK-058 | Contrato `openapi.yaml` exportado y congelado; scaffold BE con `/health` verde y CI verde; esquema SQLite completo migrado; `TenantContext` con prueba cross-tenant; `Money` y `Calculator` con AC-001; FE arranca sobre mocks. **Demo:** `GET /health`, `openapi.yaml` navegable, FE corriendo con MSW. |
| G1 | lun 30-nov EOD | TASK-006, TASK-007, TASK-010, TASK-011, TASK-012, TASK-013, TASK-014, TASK-015, TASK-016, TASK-017, TASK-029, TASK-030, TASK-031, TASK-046, TASK-050 | **Slice 1 — Preparar y cotizar:** login real, configuración del negocio, usuarios, catálogo, clientes, borrador con líneas y desglose calculado por el servidor, vista previa. **Demo:** Admin configura el negocio y crea un Vendedor; el Vendedor arma un borrador y ve los totales correctos (AC-001). |
| G2 | mar 1-dic EOD | TASK-018, TASK-019, TASK-023, TASK-024, TASK-026, TASK-027, TASK-032, TASK-042, TASK-043, TASK-051, TASK-052, TASK-054, TASK-060 | **Slice 2 — Emitir, compartir y responder:** emisión con número y PDF, enlace público, compartición registrada, portal del cliente (aceptar/rechazar/ajuste), vencimiento. **Demo:** emitir → copiar enlace → registrar compartición → el cliente acepta en el portal desde el celular; **vincular un cliente por Telegram (TASK-060)**. |
| G3 | mié 2-dic mediodía | TASK-020, TASK-021, TASK-022, TASK-028, TASK-034, TASK-035, TASK-036, TASK-053, TASK-055, TASK-061, TASK-062 | **Slice 3 — Ciclo completo y calidad:** respuesta manual, versionado, anulación, duplicado, conversión a pedido, auditoría, suite de seguridad/concurrencia, latencia, backup/restore, staging. **Demo:** flujo completo incluyendo rechazo → nueva versión → reemplazo, y pedido creado; **enviar la cotización por Telegram y que el cliente responda con los botones (TASK-061/062)**. |
| G4 | mié 2-dic EOD (congelación) | TASK-033, TASK-037, TASK-038, TASK-056, TASK-057 | **Release candidate:** E2E verde, Tier 2 integrado (estados de pedido, conteos, auditoría UI, i18n verificada), guion de demo, checklist de release P0 (`IMPLEMENTATION_GUIDELINES.md §17`). **Congelación de funcionalidades.** |

## Colas

### BE-1 — Plataforma, datos y operación

| # | Tarea | Qué entrega | Prob h-eq | Inicia tras | Cierra tras | Gate |
|---:|---|---|---:|---|---|---|
| 1 | TASK-002 | Scaffold FastAPI y healthcheck | 1.5 | — | — | G0 |
| 2 | TASK-041 | Pipeline CI con pytest y validaciones | 3 | TASK-002 | — | G0 |
| 3 | TASK-003 | SQLite WAL y migración inicial | 3.5 | TASK-002, TASK-004 | — | G0 |
| 4 | TASK-005 | TenantContext y repositorios con filtro obligatorio | 3 | TASK-003 | — | G0 |
| 5 | TASK-006 | Login, sesiones opacas y CSRF | 4 | TASK-005 | — | G1 |
| 6 | TASK-013 | Catálogo, impuestos y validación de logo | 4 | TASK-005 | — | G1 |
| 7 | TASK-014 | Configuración del tenant y snapshot de configuración | 2.5 | TASK-013 | — | G1 |
| 8 | TASK-012 | Clientes con unicidad y baja lógica | 3 | TASK-005 | — | G1 |
| 9 | TASK-007 | Alta de tenant, primer Admin y roles | 5 | TASK-006 | — | G1 |
| 10 | TASK-046 | Recuperación de contraseña (API-003/004) | 3 | TASK-006, TASK-007 | — | G1 |
| 11 | TASK-042 | Seed idempotente con 2 tenants | 2.5 | TASK-006 | TASK-013, TASK-012 | G2 |
| 12 | TASK-043 | Staging temprano con nginx y logs redactados | 4.5 | TASK-002, TASK-041 | — | G2 |
| 13 | TASK-036 | Despliegue, logging, backup y demo | 5 | TASK-043 | — | G3 |
| 14 | TASK-035 | Latencia AC-032 y checklist anti-P2 | 4 | TASK-018, TASK-043 | — | G3 |
| 15 | TASK-039 | Revisión de privacidad P1 | 1.5 | TASK-029 | — | — |
| 16 | TASK-040 | Evidencia completa de restauración P1 | 3 | TASK-036 | — | — |

### BE-2 — Núcleo de cotización

| # | Tarea | Qué entrega | Prob h-eq | Inicia tras | Cierra tras | Gate |
|---:|---|---|---:|---|---|---|
| 1 | TASK-009 | Money y Calculator base | 4 | TASK-002 | — | G0 |
| 2 | TASK-010 | Prorrateo, residuo y división por cero | 4 | TASK-009 | — | G1 |
| 3 | TASK-011 | StateMachine de cotización y eventos | 4 | TASK-003 | — | G1 |
| 4 | TASK-015 | IdempotencyService sin secretos | 4 | TASK-003 | — | G1 |
| 5 | TASK-016 | Borrador, líneas y vista previa no oficial | 5.5 | TASK-010, TASK-015, TASK-005 | — | G1 |
| 6 | TASK-017 | Numeración transaccional por tenant y año | 2.5 | TASK-003, TASK-005 | — | G1 |
| 7 | TASK-018 | Emisión transaccional y snapshot inmutable | 6.5 | TASK-016, TASK-017, TASK-014 | — | G2 |
| 8 | TASK-023 | Vencimiento programado y por consulta | 3 | TASK-018 | — | G2 |
| 8a | TASK-060 | Telegram: puerto, cliente Bot API y vinculación de cliente (API-049/050) | 3.5 | TASK-005, TASK-012 | — | G2 |
| 8b | TASK-061 | Telegram: envío de cotización y respuesta por botones (API-051) | 4.5 | TASK-018, TASK-060 | TASK-024, TASK-027 | G3 |
| 9 | TASK-022 | Duplicado, búsqueda e historial | 5 | TASK-011, TASK-016 | — | G3 |
| 10 | TASK-021 | Versionado y regla de reemplazo | 5 | TASK-018, TASK-026 | — | G3 |

### BE-3 — Contrato, PDF, enlace público y ciclo

| # | Tarea | Qué entrega | Prob h-eq | Inicia tras | Cierra tras | Gate |
|---:|---|---|---:|---|---|---|
| 1 | TASK-004 | Cierre documental v1.1 de arquitectura | 1.5 | — | — | G0 |
| 2 | TASK-001 | Contrato API completo (C0): esquemas Pydantic + stubs de API-001…052 → openapi.yaml | 5 | TASK-002 | — | G0 |
| 3 | TASK-008 | Contrato API de catálogo, clientes y cotización — ABSORBIDA por TASK-001 | 0 | TASK-001 | — | G0 |
| 4 | TASK-025 | Contrato API público, pedidos, auditoría y conteos — ABSORBIDA por TASK-001 | 0 | TASK-001 | — | G0 |
| 5 | TASK-029 | Auditoría, API-047 y redacción de logs | 5 | TASK-005 | — | G1 |
| 6 | TASK-019 | Renderizador ReportLab y PDF oficial | 7.5 | TASK-009, TASK-003 | — | G2 |
| 7 | TASK-026 | Token público, API-033 y rate limit | 6.5 | TASK-005 | TASK-018 | G2 |
| 8 | TASK-024 | Compartición manual y activación del token | 2.5 | TASK-018, TASK-026 | — | G2 |
| 9 | TASK-020 | Anulación y revocación de token | 2.5 | TASK-018, TASK-026 | — | G3 |
| 10 | TASK-027 | Portal público, vista y respuesta del cliente | 6.5 | TASK-023, TASK-026, TASK-024 | — | G2 |
| 11 | TASK-028 | Respuesta manual y conversión única a pedido | 5 | TASK-018, TASK-023, TASK-024 | — | G3 |
| 12 | TASK-034 | Seguridad, cross-tenant, idempotencia y concurrencia | 6.5 | TASK-029, TASK-027, TASK-028, TASK-021, TASK-020, TASK-024 | — | G3 |
| 13 | TASK-037 | Ciclo del pedido P1 | 4 | TASK-028 | — | G4 |
| 14 | TASK-038 | Conteos simples P1 | 3 | TASK-028 | — | G4 |
| 15 | TASK-044 | Capacidad inicial P1 | 4 | TASK-035 | — | — |
| 16 | TASK-045 | Revisión formal de seguridad P1 | 2.5 | TASK-034, TASK-043 | — | — |


## Tareas

### TASK-001: Contrato API completo (C0): esquemas Pydantic + stubs de API-001…052 → openapi.yaml
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 3.5 / 5 h-eq (opt/prob)
- **Tipo:** contract
- **Requisitos:** RF-001, RF-002, RF-003, RF-004, RF-005, RF-006, RF-013, RF-017, RF-023, RF-025, RF-026, RF-029
- **Criterios:** AC-001, AC-003, AC-018, AC-020, AC-021, AC-027, AC-028, AC-029, AC-030, AC-037, AC-038, AC-043
- **Componentes:** CMP-001, CMP-002, CMP-003, CMP-004, CMP-005, CMP-006, CMP-007, CMP-009, CMP-010, CMP-011, CMP-012, CMP-013
- **Dependencias:** TASK-002
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/schemas/*.py, app/api/v1/*.py (stubs), app/api/public/quotes.py (stub), scripts/export_openapi.py, docs/api/openapi.yaml
- **Definición de hecho:** **Absorbe TASK-008 y TASK-025** (un solo bloque C0). Esquemas Pydantic reales y ejemplos tomados de `API_CONTRACTS.md` para API-001…052 sin P2, **más API-049…052 de Telegram (`plan_telegram.md` §4) y `features.telegram_enabled` en API-005**; todos los routers registrados en `app/main.py` **una sola vez** y respondiendo `501` `application/problem+json`; `scripts/export_openapi.py` genera `docs/api/openapi.yaml`; montos como string; `Idempotency-Key`/`If-Match`/`X-CSRF-Token` documentados; cookies HttpOnly; sin secretos. **Congelado al cierre de G0**: todo cambio posterior va en PR etiquetado `contract-change` y avisa al carril FE; cambios incompatibles requieren acuerdo explícito. CI falla si `openapi.yaml` difiere del exportado.
- **Contexto mínimo:** `docs/architecture/API_CONTRACTS.md:70`, `docs/architecture/package.md:89`, `docs/spec.md:82`.

### TASK-002: Scaffold FastAPI y healthcheck
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 1.5 / 1.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-026, RNF-011
- **Criterios:** AC-021
- **Componentes:** CMP-001, CMP-013
- **Dependencias:** —
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/main.py, app/settings.py, app/api/v1/errors.py, tests/unit/test_health.py
- **Definición de hecho:** `/health` verde; `SECRET_KEY`/`CSRF_SECRET` obligatorios por entorno; arranque sin secretos falla; `X-Correlation-Id`; estructura `app/` según `IMPLEMENTATION_GUIDELINES.md §2`; `domain/ports.py` con interfaces `AuditPort`, `ClockPort`, `PdfPort`, `TokenGeneratorPort`, `RateLimitPort` (los demás carriles programan contra ellas desde el minuto 0). **Es lo primero que se ejecuta**: el contrato code-first (TASK-001) necesita el scaffold.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:91`, `docs/architecture/API_CONTRACTS.md:401`.

### TASK-003: SQLite WAL y migración inicial
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 3 / 3.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-001, RF-029, RNF-005, BR-001
- **Criterios:** AC-027, AC-031, AC-039
- **Componentes:** CMP-013
- **Dependencias:** TASK-002, TASK-004
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/infrastructure/db/base.py, app/infrastructure/db/session.py, alembic/versions/0001_initial.py
- **Definición de hecho:** WAL, `busy_timeout`, `PRAGMA foreign_keys=ON` por conexión; **la migración 0001 crea TODAS las tablas de `DATA_MODEL.md`** (incluye `global_discount_bp`, `replacement_skipped_reason`, `unit`, `conditions`, `notes`, `cancellation_reason`) para que ningún otro carril necesite migraciones; `tenant_id` en tablas de negocio; up/down. Los cambios de esquema posteriores los hace solo BE-1 (único dueño de migraciones).
- **Contexto mínimo:** `docs/architecture/DATA_MODEL.md`, `docs/architecture/ARCHITECTURE_RISKS.md:27`.

### TASK-004: Cierre documental v1.1 de arquitectura
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 1.5 / 1.5 h-eq (opt/prob)
- **Tipo:** infra
- **Requisitos:** RF-001, RF-025, RNF-001, BR-013
- **Criterios:** AC-020, AC-027, AC-031
- **Componentes:** CMP-001, CMP-009, CMP-013
- **Dependencias:** —
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/architecture/package.md, docs/architecture/ARCHITECTURE.md, docs/architecture/API_CONTRACTS.md, docs/architecture/DATA_MODEL.md, docs/architecture/ARCHITECTURE_RISKS.md, docs/architecture/ARCHITECTURE_TRACEABILITY.md
- **Definición de hecho:** unificar DRV; **incorporar CR-012 (tablas `telegram_*`, canal `TELEGRAM`, API-049…052 según `plan_telegram.md` §4–5)**; definir `global_discount_bp` al emitir; agregar `replacement_skipped_reason`; cross-tenant 404 en matriz; rate limit por IP bucket; v1.1 con changelog. Sin cambiar decisiones sin CR nuevo. **Debe cerrar antes de TASK-003** (el esquema depende de estas definiciones).
- **Contexto mínimo:** pendientes listados por el usuario; `docs/architecture/API_CONTRACTS.md:58`; `docs/architecture/IMPLEMENTATION_GUIDELINES.md:170`.

### TASK-005: TenantContext y repositorios con filtro obligatorio
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 2.5 / 3 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-001, RF-002, RNF-001, BR-001
- **Criterios:** AC-027, AC-031, AC-037
- **Componentes:** CMP-002, CMP-003, CMP-013
- **Dependencias:** TASK-003
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/application/tenant_context.py, app/infrastructure/db/repositories.py, tests/integration/test_ac031_tenant_isolation.py
- **Definición de hecho:** firma `get(tenant_id, id)`; prohibido `get(id)` global; prueba A→B devuelve 404 para cada repositorio.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:199`, `docs/spec.md:478`.

### TASK-006: Login, sesiones opacas y CSRF
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-002, RF-026, RNF-007, BR-001
- **Criterios:** AC-021, AC-028, AC-037
- **Componentes:** CMP-002, CMP-013
- **Dependencias:** TASK-005
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/auth.py, app/application/auth_service.py, app/infrastructure/security/password_hasher.py, tests/security/test_ac021_security.py
- **Definición de hecho:** API-001/002/005; Argon2id; email global único; 6 fallos → 429; sesión 8 h; CSRF en mutaciones; logs sin password. (Recuperación de contraseña API-003/004 → TASK-046.)
- **Contexto mínimo:** `docs/architecture/SECURITY_DESIGN.md:234`, `docs/architecture/SECURITY_DESIGN.md:268`.

### TASK-007: Alta de tenant, primer Admin y roles
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 3.5 / 5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-002, RF-026, RNF-001, BR-001
- **Criterios:** AC-027, AC-028, AC-037
- **Componentes:** CMP-002, CMP-003
- **Dependencias:** TASK-006
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/platform.py, app/api/v1/users.py, app/application/tenant_service.py, tests/integration/test_ac028_users_tenants.py
- **Definición de hecho:** API-006/009/010/011/045/048 (alta de tenant, usuarios, roles, activar/desactivar tenant, enlace de recuperación); `PLATFORM_ADMIN` sin datos comerciales; Vendedor solo propias; cross-tenant 404; CL-015/CL-016 cubiertos.
- **Contexto mínimo:** `docs/spec.md:54`, `docs/architecture/API_CONTRACTS.md:74`.

### TASK-008: Contrato API de catálogo, clientes y cotización — ABSORBIDA por TASK-001
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 0 / 0 h-eq (opt/prob)
- **Tipo:** contract
- **Requisitos:** RF-003, RF-004, RF-005, RF-006
- **Criterios:** AC-001, AC-003, AC-029, AC-030, AC-038
- **Componentes:** CMP-004, CMP-005, CMP-006, CMP-007
- **Dependencias:** TASK-001
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/api/openapi.yaml
- **Definición de hecho:** Sin trabajo propio: se entrega dentro de TASK-001 (C0). Se conserva el ID por trazabilidad.
- **Contexto mínimo:** `docs/architecture/API_CONTRACTS.md:87`, `docs/spec.md:82`.

### TASK-009: Money y Calculator base
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 2 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-006, BR-002, BR-004, BR-017
- **Criterios:** AC-001, AC-038
- **Componentes:** CMP-007
- **Dependencias:** TASK-002
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/domain/money.py, app/domain/calculator.py, tests/unit/test_ac001_calculation.py, tests/unit/test_ac038_validation.py
- **Definición de hecho:** Decimal/centavos, HALF_UP, basis points, sin `float`; caso AC-001 exacto; cantidades/precios/descuentos inválidos rechazados.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:110`, `docs/spec.md:298`.

### TASK-010: Prorrateo, residuo y división por cero
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-006, BR-004
- **Criterios:** AC-002, AC-038
- **Componentes:** CMP-007
- **Dependencias:** TASK-009
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/domain/proration.py, tests/unit/test_ac002_proration.py
- **Definición de hecho:** residuo a mayor base, empate por orden; base cero con descuento global >0 rechaza; 200 líneas deterministas.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:128`, `docs/spec.md:304`.

### TASK-011: StateMachine de cotización y eventos
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-013, RF-014, RF-015, RF-016, RF-021, BR-018, BR-019, BR-021
- **Criterios:** AC-006, AC-043
- **Componentes:** CMP-006, CMP-012
- **Dependencias:** TASK-003
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/domain/state_machine.py, app/infrastructure/db/models.py, tests/unit/test_ac006_states.py
- **Definición de hecho:** estados de `docs/spec.md:159`; `state_events` con `correlation_id`; transición inválida 409 sin mutación.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:157`, `docs/spec.md:177`.

### TASK-012: Clientes con unicidad y baja lógica
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 2 / 3 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-004, RF-024, BR-014, BR-022
- **Criterios:** AC-019, AC-030
- **Componentes:** CMP-005, CMP-013
- **Dependencias:** TASK-005
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/customers.py, app/application/customer_service.py, tests/integration/test_ac030_customers.py, tests/integration/test_ac019_soft_delete.py
- **Definición de hecho:** API-012–015; identificación normalizada única por tenant; `deleted_at`; histórico conservado.
- **Contexto mínimo:** `docs/spec.md:472`, `docs/architecture/DATA_MODEL.md:176`.

### TASK-013: Catálogo, impuestos y validación de logo
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-001, RF-003, RF-024, BR-014
- **Criterios:** AC-019, AC-029
- **Componentes:** CMP-003, CMP-004, CMP-013
- **Dependencias:** TASK-005
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/catalog.py, app/application/catalog_service.py, tests/integration/test_ac029_catalog.py
- **Definición de hecho:** API-016–022; `reference`, `unit`, `default_tax_id`; inactivos no se ofrecen; logo PNG/JPG ≤2 MB.
- **Contexto mínimo:** `docs/spec.md:466`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:219`.

### TASK-014: Configuración del tenant y snapshot de configuración
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 2 / 2.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-001, BR-002, BR-006
- **Criterios:** AC-027, AC-039
- **Componentes:** CMP-003, CMP-006
- **Dependencias:** TASK-013
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/tenant.py, app/application/tenant_service.py, tests/integration/test_ac027_tenant_config.py
- **Definición de hecho:** API-007/008; COP/2 decimales/`America/Bogota` fijos; días de vigencia, prefijo, impuestos, condiciones y conversión; cambios no afectan emitidas.
- **Contexto mínimo:** `docs/spec.md:454`, `docs/spec.md:528`.

### TASK-015: IdempotencyService sin secretos
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-017, RF-021, BR-021, RNF-012
- **Criterios:** AC-043
- **Componentes:** CMP-006, CMP-013
- **Dependencias:** TASK-003
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/application/idempotency_service.py, app/infrastructure/db/models.py, tests/integration/test_ac043_concurrency.py
- **Definición de hecho:** `idempotency_records(scope, hash)` 24 h; reintento devuelve misma respuesta; filtro `password|token|session|csrf|authorization`; fallo no cachea.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:175`, `docs/architecture/SECURITY_DESIGN.md:245`.

### TASK-016: Borrador, líneas y vista previa no oficial
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 4 / 5.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-005, RF-006, BR-004, BR-017
- **Criterios:** AC-001, AC-003, AC-038
- **Componentes:** CMP-006, CMP-007
- **Dependencias:** TASK-010, TASK-015, TASK-005
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/quotes.py, app/application/quote_service.py, app/application/calculation_service.py, tests/integration/test_ac001_calculation_api.py
- **Definición de hecho:** API-024/026/046; `unit`, `conditions`, `notes`, descuento global mutables; preview sin número ni BLOB; recálculo determinista.
- **Contexto mínimo:** `docs/architecture/API_CONTRACTS.md:231`, `docs/architecture/API_CONTRACTS.md:343`.

### TASK-017: Numeración transaccional por tenant y año
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 2 / 2.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-008, BR-009
- **Criterios:** AC-005
- **Componentes:** CMP-006, CMP-013
- **Dependencias:** TASK-003, TASK-005
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/domain/numbering.py, app/infrastructure/db/models.py, tests/integration/test_ac005_numbering.py
- **Definición de hecho:** `PREFIJO-AAAA-NNNN`; secuencia independiente por tenant/año; borrador no consume; anulada no libera; `BEGIN IMMEDIATE`.
- **Contexto mínimo:** `docs/spec.md:322`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:186`.

### TASK-018: Emisión transaccional y snapshot inmutable
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 5 / 6.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-007, RF-008, BR-002, BR-003, BR-009
- **Criterios:** AC-004, AC-033, AC-039
- **Componentes:** CMP-006, CMP-008
- **Dependencias:** TASK-016, TASK-017, TASK-014
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/application/issuing_service.py, app/infrastructure/db/models.py, tests/integration/test_ac004_emission_pdf.py, tests/integration/test_issue_failure_no_number.py
- **Definición de hecho:** API-028; número+snapshot+PDF en una transacción; fallo PDF conserva Borrador y no quema número; `valid_until` `-05:00`. Usa `PdfPort` con **renderer stub determinista** hasta que TASK-019 se integre (no se bloquean entre sí).
- **Contexto mínimo:** `docs/spec.md:316`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:186`.

### TASK-019: Renderizador ReportLab y PDF oficial
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 6 / 7.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-007, RNF-003, BR-002
- **Criterios:** AC-003, AC-033, AC-039
- **Componentes:** CMP-008
- **Dependencias:** TASK-009, TASK-003
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/infrastructure/pdf/reportlab_renderer.py, app/api/v1/quotes_pdf.py, tests/pdf/test_ac033_pdf.py, tests/pdf/test_ac039_snapshot.py
- **Definición de hecho:** PDF ≤10 s; Helvetica; número, vigencia, cliente, vendedor, líneas, impuestos, total, condiciones, razón social/NIT, dirección, teléfono y correo; **aplica logo PNG/JPG y color primario si existen**; `sha256` y BLOB; **API-032** (descarga PDF interno) y **API-046** (vista previa con marca de agua, sin número ni BLOB); se conecta a TASK-018 reemplazando el stub de `PdfPort`.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:219`, `docs/spec.md:490`.

### TASK-020: Anulación y revocación de token
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 2 / 2.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-021, BR-019, BR-013
- **Criterios:** AC-016, AC-020
- **Componentes:** CMP-006, CMP-009
- **Dependencias:** TASK-018, TASK-026
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/quotes.py, app/application/cancellation_service.py, tests/integration/test_ac016_cancel.py
- **Definición de hecho:** API-027; motivo obligatorio; terminal; revoca token; conserva PDF; bloquea responder/compartir/convertir.
- **Contexto mínimo:** `docs/spec.md:388`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:228`.

### TASK-021: Versionado y regla de reemplazo
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 4 / 5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-015, BR-008, BR-018, BR-021
- **Criterios:** AC-010
- **Componentes:** CMP-006, CMP-009
- **Dependencias:** TASK-018, TASK-026
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/quotes.py, app/application/versioning_service.py, tests/integration/test_ac010_versioning.py
- **Definición de hecho:** API-030; vN `BORRADOR` con `previous_version_id`; reemplazo al compartir vN; guardia `ACEPTADA|CONVERTIDA` con `replacement_skipped_reason` si CR-005 aplica.
- **Contexto mínimo:** `docs/spec.md:352`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:169`.

### TASK-022: Duplicado, búsqueda e historial
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 4 / 5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-019, RF-020
- **Criterios:** AC-014, AC-015
- **Componentes:** CMP-006, CMP-012
- **Dependencias:** TASK-011, TASK-016
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/quotes.py, app/application/search_service.py, tests/integration/test_ac014_search_history.py, tests/integration/test_ac015_duplicate.py
- **Definición de hecho:** API-023/025/031/040; filtros número/cliente/vendedor/estado/fecha/valor; duplicado sin estado, token, respuesta ni número.
- **Contexto mínimo:** `docs/spec.md:376`, `docs/spec.md:382`.

### TASK-023: Vencimiento programado y por consulta
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 2 / 3 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-016, BR-006, BR-013
- **Criterios:** AC-011
- **Componentes:** CMP-006, CMP-010
- **Dependencias:** TASK-018
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/application/expiration_service.py, app/api/v1/quotes.py, tests/integration/test_ac011_expiration.py
- **Definición de hecho:** job idempotente + evaluación al consultar/respetar; `valid_until` 23:59:59 Bogotá; vencida bloquea respuesta/conversión y permite nueva versión.
- **Contexto mínimo:** `docs/spec.md:358`, `docs/spec.md:141`.

### TASK-024: Compartición manual y activación del token
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 2 / 2.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-011, RF-031, RNF-010, BR-012
- **Criterios:** AC-004, AC-006
- **Componentes:** CMP-009, CMP-012
- **Dependencias:** TASK-018, TASK-026
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/sharing.py, app/application/sharing_service.py, tests/integration/test_ac006_states.py
- **Definición de hecho:** API-029; registra canal/fecha/destinatario; pasa a `ENVIADA`; **no devuelve URL ni token**; etiqueta “registrado por usuario”. El canal `TELEGRAM` no pasa por API-029: lo registra TASK-061 con `verified=true` (CR-012).
- **Contexto mínimo:** `docs/architecture/API_CONTRACTS.md:275`, `docs/architecture/SECURITY_DESIGN.md:245`.

### TASK-025: Contrato API público, pedidos, auditoría y conteos — ABSORBIDA por TASK-001
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 0 / 0 h-eq (opt/prob)
- **Tipo:** contract
- **Requisitos:** RF-013, RF-017, RF-023, RF-025, RF-029
- **Criterios:** AC-007, AC-008, AC-012, AC-018, AC-020, AC-043
- **Componentes:** CMP-009, CMP-010, CMP-011, CMP-012, CMP-013
- **Dependencias:** TASK-001
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/api/openapi.yaml
- **Definición de hecho:** Sin trabajo propio: se entrega dentro de TASK-001 (C0). Se conserva el ID por trazabilidad.
- **Contexto mínimo:** `docs/architecture/API_CONTRACTS.md:326`, `docs/architecture/API_CONTRACTS.md:365`.

### TASK-026: Token público, API-033 y rate limit
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 5 / 6.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-009, RF-025, RNF-007, BR-013
- **Criterios:** AC-020
- **Componentes:** CMP-009, CMP-010, CMP-013
- **Dependencias:** TASK-005
- **Puede cerrarse solo después de:** TASK-018
- **Archivos esperados:** app/domain/token.py, app/application/public_link_service.py, app/infrastructure/security/rate_limiter.py, tests/security/test_ac020_token.py
- **Definición de hecho:** 256 bits, hash SHA-256; URL solo en API-033; rotación con auditoría; lectura `valid_until +30 días`, acciones solo hasta `valid_until`; rate limit por token y IP `/24`; inválido 404 neutral. Dominio (token, hash, rate limiter) arranca con TASK-005; **el endpoint API-033 se integra al cerrar TASK-018**.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:228`, `docs/spec.md:412`.

### TASK-027: Portal público, vista y respuesta del cliente
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 5 / 6.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-012, RF-013, BR-005, BR-013
- **Criterios:** AC-007, AC-008, AC-020
- **Componentes:** CMP-010, CMP-012
- **Dependencias:** TASK-023, TASK-026, TASK-024
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/public/quotes.py, app/application/public_quote_service.py, tests/integration/test_ac007_view_evidence.py, tests/integration/test_ac008_portal_response.py
- **Definición de hecho:** API-041–043; bot conocido no cambia a `VISTA`; navegador real registra `first_viewed_at`, `view_count`, `last_viewed_at`; aceptar/rechazar/ajustar con registro sin token completo ni IP/UA; la lógica vive en `PublicQuoteService.respond(..., channel)` para que TASK-061 la reutilice con canal `TELEGRAM` (CR-012).
- **Contexto mínimo:** `docs/spec.md:334`, `docs/spec.md:340`, `docs/architecture/ARCHITECTURE_RISKS.md:26`.

### TASK-028: Respuesta manual y conversión única a pedido
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 4 / 5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-014, RF-017, BR-007, BR-011, BR-016
- **Criterios:** AC-009, AC-012
- **Componentes:** CMP-006, CMP-011
- **Dependencias:** TASK-018, TASK-023, TASK-024
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/responses.py, app/api/v1/orders.py, app/application/order_service.py, tests/integration/test_ac009_manual_response.py, tests/integration/test_ac012_conversion.py
- **Definición de hecho:** API-034/035/036/037; doble conversión → 201 y 409; `UNIQUE(quote_version_id)`; pedido `PENDIENTE` con snapshot.
- **Contexto mínimo:** `docs/spec.md:346`, `docs/spec.md:364`.

### TASK-029: Auditoría, API-047 y redacción de logs
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 4 / 5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-023, RF-026, RNF-008, BR-020
- **Criterios:** AC-018, AC-021
- **Componentes:** CMP-012, CMP-013
- **Dependencias:** TASK-005
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/infrastructure/logging.py, app/api/v1/audit.py, deploy/logging.yaml, tests/security/test_ac018_audit.py
- **Definición de hecho:** `audit_logs` append-only con `AuditService.record()` disponible para todos los carriles desde G1 (la interfaz `AuditPort` existe desde TASK-002); API-047 solo Admin; sin password/token/sesión; filtro de aplicación y redacción `/c/{token}` y `/public/v1/quotes/{token}`.
- **Contexto mínimo:** `docs/architecture/SECURITY_DESIGN.md:148`, `docs/architecture/SECURITY_DESIGN.md:234`.

### TASK-034: Seguridad, cross-tenant, idempotencia y concurrencia
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 5 / 6.5 h-eq (opt/prob)
- **Tipo:** integration
- **Requisitos:** RF-026, RNF-001, RNF-012, BR-021
- **Criterios:** AC-021, AC-031, AC-037, AC-043
- **Componentes:** CMP-002, CMP-006, CMP-011, CMP-013
- **Dependencias:** TASK-029, TASK-027, TASK-028, TASK-021, TASK-020, TASK-024
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** tests/security/test_ac021_security.py, tests/integration/test_ac031_tenant_isolation.py, tests/integration/test_ac043_concurrency.py
- **Definición de hecho:** todas las pruebas de `SECURITY_DESIGN.md:234`; doble acción → una transición válida; P2 no aparece en diff. Consolida las pruebas que cada tarea ya aportó; **ya no depende del frontend** (la verificación UI vive en TASK-057).
- **Contexto mínimo:** `docs/architecture/SECURITY_DESIGN.md:234`, `docs/spec.md:551`.

### TASK-035: Latencia AC-032 y checklist anti-P2
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 2.5 / 4 h-eq (opt/prob)
- **Tipo:** integration
- **Requisitos:** RNF-002, RNF-012
- **Criterios:** AC-032
- **Componentes:** CMP-006, CMP-013
- **Dependencias:** TASK-018, TASK-043
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** tests/performance/test_ac032_latency.py, docs/quality/AC-032.md
- **Definición de hecho:** medir p95 ≤500 ms y cálculo ≤200 ms; dataset 10 tenants/50 usuarios/20 concurrentes; sin afirmar SLA; checklist P2 vacío; ejecutar contra staging con flujo de emisión ya funcional (G3).
- **Contexto mínimo:** `docs/spec.md:484`, `docs/architecture/ARCHITECTURE_RISKS.md:24`.

### TASK-036: Despliegue, logging, backup y demo
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 4 / 5 h-eq (opt/prob)
- **Tipo:** infra
- **Requisitos:** RF-029, RNF-005, RNF-007, RNF-009
- **Criterios:** AC-021, AC-026, AC-033
- **Componentes:** CMP-008, CMP-013
- **Dependencias:** TASK-043
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/operations.md, scripts/backup.sh, scripts/restore.sh
- **Definición de hecho:** backup diario documentado (`sqlite3 .backup`); procedimiento restore probado una vez con dataset del seed; evidencia RPO/RTO preliminar. El guion de demo pasa a TASK-057.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:304`, `docs/architecture/SECURITY_DESIGN.md:148`.

### TASK-041: Pipeline CI con pytest y validaciones
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 1 / 3 h-eq (opt/prob)
- **Tipo:** infra
- **Requisitos:** RF-026, RNF-011, RNF-012
- **Criterios:** AC-021, AC-043
- **Componentes:** CMP-013
- **Dependencias:** TASK-002
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** .github/workflows/ci.yml, requirements-dev.txt, scripts/ci_checks.py
- **Definición de hecho:** CI ejecuta `compileall`, `pytest`, build del SPA (`npm --prefix web run build`), exportación de `openapi.yaml` + verificación de diff, y verificaciones de redacción de secretos; falla si hay secretos o P2 en diff. **Actualizar `tools/check_plan.py` al modelo por carriles v0.3** (valida carriles, dependencias y gates en lugar de las 30 h de v0.2).
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:304`, `docs/spec.md:551`.

### TASK-042: Seed idempotente con 2 tenants
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 1.5 / 2.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-001, RF-002, RF-003, RF-004
- **Criterios:** AC-027, AC-028, AC-029, AC-030
- **Componentes:** CMP-002, CMP-003, CMP-004, CMP-005
- **Dependencias:** TASK-006
- **Puede cerrarse solo después de:** TASK-013, TASK-012
- **Archivos esperados:** scripts/seed.py, docs/seed.md
- **Definición de hecho:** crear `PLATFORM_ADMIN`, 2 tenants con Admin/Vendedor, catálogo mínimo e impuestos, cliente demo y 1–2 cotizaciones de ejemplo cuando existan TASK-012/013/016; repetir seed no duplica; credenciales solo por entorno, sin secretos en repo. **Versión mínima (usuarios) disponible tras TASK-006** para que FE integre con datos reales.
- **Contexto mínimo:** `docs/architecture/DATA_MODEL.md`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:304`.

### TASK-043: Staging temprano con nginx y logs redactados
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 2.5 / 4.5 h-eq (opt/prob)
- **Tipo:** infra
- **Requisitos:** RF-026, RF-029, RNF-007, RNF-009
- **Criterios:** AC-021, AC-026, AC-033
- **Componentes:** CMP-013
- **Dependencias:** TASK-002, TASK-041
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** deploy/nginx.conf, deploy/logging.yaml, Dockerfile, docker-compose.yml, docs/staging.md
- **Definición de hecho:** staging reproducible con `docker compose up` (API + SPA estático + nginx) con `/health`, HTTPS/headers y redacción de `/c/{token}` y `/public/v1/quotes/{token}` en proxy y aplicación; sin token en logs; sirve de entorno de integración FE↔BE y de demo.
- **Contexto mínimo:** `docs/architecture/SECURITY_DESIGN.md:148`, `docs/architecture/SECURITY_DESIGN.md:234`.

### TASK-046: Recuperación de contraseña (API-003/004)
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 2 / 3 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-002, RF-026
- **Criterios:** AC-021, AC-028
- **Componentes:** CMP-002, CMP-013
- **Dependencias:** TASK-006, TASK-007
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/auth.py, app/application/auth_service.py, tests/security/test_ac021_password_recovery.py
- **Definición de hecho:** API-003 responde siempre `202` sin crear token ni enviar correo; API-004 acepta el token de API-048 (un solo uso, 30 min) y fija contraseña (`204`), revocando todas las sesiones; logs sin password ni token. **Faltaba en v0.2** (RF-002/RF-026 exigen recuperación y ninguna tarea cubría API-003/004).
- **Contexto mínimo:** `docs/architecture/API_CONTRACTS.md:200`, `docs/architecture/SECURITY_DESIGN.md:234`.

### TASK-037: Ciclo del pedido P1
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 3 · **Tier 2 (P1 promovida)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-018, BR-016
- **Criterios:** AC-013, AC-046
- **Componentes:** CMP-011
- **Dependencias:** TASK-028
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/application/order_service.py, tests/integration/test_ac013_order_cycle.py, tests/integration/test_ac046_order_transitions.py
- **Definición de hecho:** `PENDIENTE→ENPROCESO→COMPLETADO|CANCELADO`; terminales no se reabren; sin factura/inventario.
- **Contexto mínimo:** `docs/spec.md:370`, `docs/spec.md:569`.

### TASK-038: Conteos simples P1
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 3 · **Tier 2 (P1 promovida)** · **Estimación:** 2 / 3 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** RF-022, BR-010
- **Criterios:** AC-017
- **Componentes:** CMP-012
- **Dependencias:** TASK-028
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/api/v1/reports.py, tests/integration/test_ac017_counts.py
- **Definición de hecho:** API-039; no duplica valor por versiones reemplazadas; pedidos separados.
- **Contexto mínimo:** `docs/spec.md:394`, `docs/architecture/API_CONTRACTS.md:407`.

### TASK-039: Revisión de privacidad P1
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 4 · **Tier 3 (P1 evidencia)** · **Estimación:** 1 / 1.5 h-eq (opt/prob)
- **Tipo:** integration
- **Requisitos:** RF-027, RNF-009, BR-015
- **Criterios:** AC-022
- **Componentes:** CMP-012, CMP-013
- **Dependencias:** TASK-029
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/quality/privacy-review.md, tests/integration/test_ac022_privacy_review.py
- **Definición de hecho:** aviso de finalidad, minimización y proceso manual documentado; **no certifica cumplimiento legal**.
- **Contexto mínimo:** `docs/spec.md:424`, `docs/spec.md:645`.

### TASK-040: Evidencia completa de restauración P1
- **Carril:** BE-1 (Plataforma, datos y operación) · **Owner:** backend · **Ola:** 4 · **Tier 3 (P1 evidencia)** · **Estimación:** 2 / 3 h-eq (opt/prob)
- **Tipo:** infra
- **Requisitos:** RF-029, RNF-005
- **Criterios:** AC-026
- **Componentes:** CMP-013
- **Dependencias:** TASK-036
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/quality/AC-026-restore.md
- **Definición de hecho:** simulacro con dataset, pérdida y tiempo medidos; consistencia de cotizaciones/PDF/auditoría; RPO/RTO reportados.
- **Contexto mínimo:** `docs/spec.md:448`.

### TASK-044: Capacidad inicial P1
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 4 · **Tier 3 (P1 evidencia)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** integration
- **Requisitos:** RNF-004
- **Criterios:** AC-034
- **Componentes:** CMP-006, CMP-013
- **Dependencias:** TASK-035
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/quality/AC-034.md, tests/performance/test_ac034_capacity.py
- **Definición de hecho:** reporte con 10 tenants/50 usuarios/20 concurrentes; sin afirmar SLA; depende de `VAL-003`.
- **Contexto mínimo:** `docs/spec.md:496`, `docs/architecture/ARCHITECTURE_RISKS.md:24`.

### TASK-045: Revisión formal de seguridad P1
- **Carril:** BE-3 (Contrato, PDF, enlace público y ciclo) · **Owner:** backend · **Ola:** 4 · **Tier 3 (P1 evidencia)** · **Estimación:** 2 / 2.5 h-eq (opt/prob)
- **Tipo:** integration
- **Requisitos:** RF-026, RNF-007, RNF-009
- **Criterios:** AC-036
- **Componentes:** CMP-012, CMP-013
- **Dependencias:** TASK-034, TASK-043
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** docs/quality/security-review.md, tests/security/test_ac036_security_review.py
- **Definición de hecho:** checklist de configuración, secretos, tokens y redacción; hallazgos cerrados o aceptados por PO; sin declaración legal.
- **Contexto mínimo:** `docs/architecture/SECURITY_DESIGN.md:148`, `docs/spec.md:551`.


### TASK-060: Telegram: puerto, cliente Bot API y vinculación de cliente
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 2 · **Tier 1 (P0, CR-012)** · **Estimación:** 2.5 / 3.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** envío por canal (RF-010 figura como P2: el agente de planificación confirma en `docs/spec.md` los RF/AC de Telegram y los traza), RF-011, RF-031, RNF-007, RNF-009
- **Criterios:** AC-TG-001, AC-TG-004, AC-TG-005 (ver `plan_telegram.md` §8)
- **Componentes:** CMP-009, CMP-012, CMP-013
- **Dependencias:** TASK-005, TASK-012
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** app/domain/ports/telegram.py, app/infrastructure/telegram/ (client.py, fake.py, poller.py, handlers.py), app/application/telegram_link_service.py, app/api/v1/customers_telegram.py, tests/integration/test_actg001_link.py, tests/security/test_actg004_secrets.py, docs/telegram.md
- **Definición de hecho:** `TelegramPort` (`send_document`, `send_message`, `answer_callback`, `get_updates`) con `FakeTelegram` para CI y cliente real sobre `httpx` (timeouts, sin reintentos ciegos); poller de long polling arrancado en el `lifespan` (offset persistido en `telegram_state`; apagado si `TELEGRAM_ENABLED=false`); API-049 genera un código de un solo uso (128 bits, solo hash en BD, 24 h) y devuelve el `deep_link` `https://t.me/<bot>?start=<code>` una sola vez; handler de `/start <code>`: código válido → crea/actualiza `telegram_customer_links` (tenant del cliente) y responde en español con el nombre del negocio; código inválido, vencido o usado → mensaje neutral y sin vincular; API-050 desvincula con auditoría; el cliente expone `telegram.status` (`NONE|PENDING|LINKED|BLOCKED`); el redactor de logs (TASK-029) oculta `bot<token>` en URLs y excepciones; `docs/telegram.md` con pasos de BotFather y variables de entorno.
- **Contexto mínimo:** `plan_telegram.md`, `docs/architecture/SECURITY_DESIGN.md:148`.

### TASK-061: Telegram: envío de cotización y respuesta por botones
- **Carril:** BE-2 (Núcleo de cotización) · **Owner:** backend · **Ola:** 3 · **Tier 1 (P0, CR-012)** · **Estimación:** 3 / 4.5 h-eq (opt/prob)
- **Tipo:** backend
- **Requisitos:** envío por canal (ver TASK-060), RF-009, RF-011, RF-012, RF-013, RF-031
- **Criterios:** AC-TG-002, AC-TG-003, AC-TG-004 (ver `plan_telegram.md` §8)
- **Componentes:** CMP-009, CMP-010, CMP-012
- **Dependencias:** TASK-018, TASK-060
- **Puede cerrarse solo después de:** TASK-024, TASK-027
- **Archivos esperados:** app/application/telegram_share_service.py, app/api/v1/sharing_telegram.py, app/infrastructure/telegram/callbacks.py, tests/integration/test_actg002_send.py, tests/integration/test_actg003_buttons.py
- **Definición de hecho:** API-051 (`Idempotency-Key` + `If-Match`): exige cotización emitida con PDF, cliente `LINKED` y token público activo (lo crea internamente si no existe; la URL solo viaja a Telegram, nunca a logs, auditoría ni idempotencia); envía `sendDocument` (PDF oficial) + mensaje resumen (número, total, vigencia) con botones `Aceptar` / `Rechazar` / `Solicitar ajuste` (`callback_data = ce:<ok|no|aj>:<short_code>`) y botón URL «Ver en web»; registra `telegram_deliveries` y una compartición canal `TELEGRAM` con `verified=true` y `message_id`, pasando a `ENVIADA` por la misma ruta de TASK-024; si Telegram falla: 502 `telegram_delivery_failed`, sin cambio de estado; mismo `Idempotency-Key` no reenvía; callbacks: `Aceptar` pide confirmación (Sí/No), `Rechazar` y `Solicitar ajuste` piden texto con `ForceReply` (`telegram_pending_inputs`, 10 min, ≤500 caracteres); todo termina en `PublicQuoteService.respond(..., channel="TELEGRAM")` (misma regla que API-043: vigencia, estado, versión reemplazada, idempotencia); el `chat_id` del callback debe coincidir con el de la entrega; doble toque o cotización ya respondida/vencida/anulada → respuesta neutral; se registra la respuesta con canal `TELEGRAM`; usa `answerCallbackQuery` siempre.
- **Contexto mínimo:** `plan_telegram.md`, `docs/spec.md:334`, `docs/spec.md:346`.

## Cuando vaya atrasado

Si tu carril está por debajo del 80 % del burn-down esperado (ver `plan.md` §5.3), avisa en `docs/status.md` y aplica el orden de recorte de `plan.md` §14: primero Tier 3, luego Tier 2. No recortes P0 sin CR-006. Telegram nunca se elimina: el recorte interno es `plan_telegram.md` §9.

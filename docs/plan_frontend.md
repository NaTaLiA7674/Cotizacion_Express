---
id: PLAN-001-FRONTEND
derivado_de: PLAN-001 v0.4
status: PROPOSED
---

# Paquete de arranque — Frontend (Cotización Express, MVP 3-dic-2026)

> Este archivo es un extracto de `plan.md` v0.3 para el equipo de **frontend**. Si hay conflicto, manda `plan.md`.

## Prompt de arranque (copiar al agente)

Eres el agente de **frontend** del proyecto Cotización Express. Entrega: **jueves 3-dic-2026**; congelación de funcionalidades: **miércoles 2-dic EOD**. Fuentes de verdad: `docs/spec.md` (SPEC-001 v0.3 FROZEN), `docs/architecture/` (ARCH-001) y este plan. Trabaja **tu cola de carril en orden** (sección «Colas»), una rama y un PR por tarea (`task/TASK-0NN-slug`), con CI verde y la prueba que referencia el AC. No añadas funcionalidad P2 ni cambies la SPEC/arquitectura (excepción aprobada: **CR-012, Telegram es P0**; lee `plan_telegram.md`): si ves una contradicción, abre un issue `contract-change` o `spec-question` y sigue con la siguiente tarea. Al cerrar cada tarea y a las 18:00 anexa a `docs/status.md`: tareas cerradas, h-eq cerradas, bloqueos y cambios de contrato.

## Reglas clave
- **Arranque:** `TASK-058` (luego `TASK-030`) sobre **mocks MSW** desde el minuto 0; cuando salga `docs/api/openapi.yaml` (TASK-001, G0) ejecuta `npm run gen:api` y regenera mocks. No esperes al backend.
- El frontend **nunca calcula dinero**: muestra los totales que devuelve el servidor.
- Todo texto visible en `web/src/i18n/es.ts`; errores `problem+json` (`title/detail/field_errors`) en español.
- Mutaciones: `X-CSRF-Token`, `Idempotency-Key` donde el contrato lo pide y `If-Match` para recursos versionados; botones deshabilitados en vuelo.
- La URL pública (API-033) se muestra **una sola vez** y no se guarda en estado persistente, URL ni almacenamiento.
- Una tarea se cierra solo tras probarse contra el backend real (staging/compose), según «Cierra tras».
- Permisos en UI son ayuda de UX; el backend decide.
- **Telegram es P0 (CR-012):** el cliente final responde por Telegram (botones del bot) o por el portal; el vendedor vincula al cliente y envía desde la web (TASK-062). El frontend nunca llama a la API de Telegram ni ve el token del bot; muestra el enlace de vinculación una sola vez.

## Calendario y gates

| Gate | Fecha límite | Contenido (tareas) | Qué se demuestra |
|---|---|---|---|
| G0 | vie 27-nov EOD | TASK-001, TASK-002, TASK-003, TASK-004, TASK-005, TASK-008, TASK-009, TASK-025, TASK-041, TASK-058 | Contrato `openapi.yaml` exportado y congelado; scaffold BE con `/health` verde y CI verde; esquema SQLite completo migrado; `TenantContext` con prueba cross-tenant; `Money` y `Calculator` con AC-001; FE arranca sobre mocks. **Demo:** `GET /health`, `openapi.yaml` navegable, FE corriendo con MSW. |
| G1 | lun 30-nov EOD | TASK-006, TASK-007, TASK-010, TASK-011, TASK-012, TASK-013, TASK-014, TASK-015, TASK-016, TASK-017, TASK-029, TASK-030, TASK-031, TASK-046, TASK-050 | **Slice 1 — Preparar y cotizar:** login real, configuración del negocio, usuarios, catálogo, clientes, borrador con líneas y desglose calculado por el servidor, vista previa. **Demo:** Admin configura el negocio y crea un Vendedor; el Vendedor arma un borrador y ve los totales correctos (AC-001). |
| G2 | mar 1-dic EOD | TASK-018, TASK-019, TASK-023, TASK-024, TASK-026, TASK-027, TASK-032, TASK-042, TASK-043, TASK-051, TASK-052, TASK-054, TASK-060 | **Slice 2 — Emitir, compartir y responder:** emisión con número y PDF, enlace público, compartición registrada, portal del cliente (aceptar/rechazar/ajuste), vencimiento. **Demo:** emitir → copiar enlace → registrar compartición → el cliente acepta en el portal desde el celular; **vincular un cliente por Telegram (TASK-060)**. |
| G3 | mié 2-dic mediodía | TASK-020, TASK-021, TASK-022, TASK-028, TASK-034, TASK-035, TASK-036, TASK-053, TASK-055, TASK-061, TASK-062 | **Slice 3 — Ciclo completo y calidad:** respuesta manual, versionado, anulación, duplicado, conversión a pedido, auditoría, suite de seguridad/concurrencia, latencia, backup/restore, staging. **Demo:** flujo completo incluyendo rechazo → nueva versión → reemplazo, y pedido creado; **enviar la cotización por Telegram y que el cliente responda con los botones (TASK-061/062)**. |
| G4 | mié 2-dic EOD (congelación) | TASK-033, TASK-037, TASK-038, TASK-056, TASK-057 | **Release candidate:** E2E verde, Tier 2 integrado (estados de pedido, conteos, auditoría UI, i18n verificada), guion de demo, checklist de release P0 (`IMPLEMENTATION_GUIDELINES.md §17`). **Congelación de funcionalidades.** |

## Colas

### FE-1 — Base, administración, maestros, portal y pedidos

| # | Tarea | Qué entrega | Prob h-eq | Inicia tras | Cierra tras | Gate |
|---:|---|---|---:|---|---|---|
| 1 | TASK-058 | Frontend scaffold: Vite/React/TS, cliente generado, mocks MSW, i18n y componentes base | 2.5 | — | TASK-001 | G0 |
| 2 | TASK-030 | Frontend de login, sesión, layout y guardas por rol | 2.5 | TASK-058 | TASK-006 | G1 |
| 3 | TASK-050 | Frontend de administración: negocio, usuarios, plataforma y recuperación | 6 | TASK-058 | TASK-007, TASK-014, TASK-013, TASK-046 | G1 |
| 4 | TASK-051 | Frontend de catálogo y clientes | 6 | TASK-058 | TASK-012, TASK-013 | G2 |
| 5 | TASK-054 | Frontend del portal público del cliente | 6 | TASK-058 | TASK-026, TASK-027 | G2 |
| 6 | TASK-032 | Frontend de emisión, PDF y compartición | 6 | TASK-031, TASK-052 | TASK-018, TASK-019, TASK-024, TASK-026 | G2 |
| 6a | TASK-062 | Frontend Telegram: vincular cliente y enviar cotización | 3 | TASK-051, TASK-032 | TASK-060, TASK-061 | G3 |
| 7 | TASK-055 | Frontend de pedidos | 4 | TASK-058 | TASK-028 | G3 |
| 8 | TASK-056 | Frontend de conteos y auditoría | 4 | TASK-058 | TASK-038, TASK-029 | G4 |
| 9 | TASK-033 | i18n, formatos y errores visibles | 1.5 | TASK-058 | — | G4 |

### FE-2 — Constructor, detalle y acciones del ciclo

| # | Tarea | Qué entrega | Prob h-eq | Inicia tras | Cierra tras | Gate |
|---:|---|---|---:|---|---|---|
| 1 | TASK-031 | Frontend del constructor de cotizaciones | 11 | TASK-058 | TASK-016, TASK-019 | G1 |
| 2 | TASK-052 | Frontend de listado, búsqueda, detalle e historial de cotizaciones | 6 | TASK-058 | TASK-022, TASK-016 | G2 |
| 3 | TASK-053 | Frontend de acciones del ciclo: anular, respuesta manual, versionar, convertir | 6 | TASK-052 | TASK-020, TASK-021, TASK-028, TASK-024 | G3 |
| 4 | TASK-057 | Pruebas E2E, calidad de UI y guion de demo | 8 | TASK-053, TASK-054, TASK-032 | TASK-034, TASK-043 | G4 |


## Tareas

### TASK-030: Frontend de login, sesión, layout y guardas por rol
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 2 / 2.5 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-002, RF-026, RNF-011
- **Criterios:** AC-021, AC-028, AC-037
- **Componentes:** CMP-001, CMP-002
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-006
- **Archivos esperados:** web/src/app/router.tsx, web/src/features/auth/, web/src/app/Layout.tsx
- **Definición de hecho:** login/logout/sesión (API-001/002/005), CSRF en mutaciones, layout y navegación por rol, guardas de ruta (solo UX; el backend decide), expiración de sesión y 401/403 con redirección clara; errores en español. Avanza sobre mocks y **cierra tras TASK-006**.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/architecture/ARCHITECTURE.md:203`.

### TASK-031: Frontend del constructor de cotizaciones
- **Carril:** FE-2 (Constructor, detalle y acciones del ciclo) · **Owner:** frontend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 8 / 11 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-005, RF-006, RF-007
- **Criterios:** AC-001, AC-003, AC-038
- **Componentes:** CMP-006, CMP-007
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-016, TASK-019
- **Archivos esperados:** web/src/features/quotes/builder/, web/src/features/quotes/components/
- **Definición de hecho:** crear/editar borrador (API-024/026 con `If-Match`; manejo de 412/409); selector de cliente con alta rápida; líneas de catálogo o ad-hoc (cantidad, unidad, precio, impuesto); descuento por línea (% o monto); descuento global %; costos adicionales gravados/no gravados; condiciones y observaciones; eliminar/reordenar líneas; **desglose y totales mostrados desde la respuesta del servidor** (guardado con debounce ≤800 ms; el servidor es la única fuente de cálculo); errores por campo (AC-038); vista previa no oficial (API-046) en pestaña nueva; botón «Emitir» enlaza al flujo de TASK-032; sin funcionalidad P2.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:215`, `docs/architecture/API_CONTRACTS.md:231`.

### TASK-032: Frontend de emisión, PDF y compartición
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 4 / 6 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-007, RF-009, RF-011, RF-031
- **Criterios:** AC-004, AC-006, AC-020, AC-033
- **Componentes:** CMP-006, CMP-009
- **Dependencias:** TASK-031, TASK-052
- **Puede cerrarse solo después de:** TASK-018, TASK-019, TASK-024, TASK-026
- **Archivos esperados:** web/src/features/issuing/, web/src/features/sharing/
- **Definición de hecho:** emitir (API-028 con `Idempotency-Key` generada por intento y `If-Match`; botón deshabilitado en vuelo; en fallo de PDF muestra error con correlation id y permite reintentar sin duplicar); descargar PDF (API-032); crear/rotar enlace (API-033) mostrando la URL **una sola vez** en un modal con «copiar» y aviso explícito, sin guardarla en estado persistente, URL ni almacenamiento; registrar compartición (API-029: canal, destinatario opcional, nota) con etiqueta «registrado por usuario, no verificado»; separar visualmente estado comercial y registro de compartición (RF-031); atajos manuales opcionales para el usuario (`mailto:`, `wa.me`, `t.me/share`) que abren la app del usuario con la URL ya copiada — **no son integración ni envío automático** (ver CR-011). **El envío real por Telegram (botón «Enviar por Telegram») lo implementa TASK-062 sobre esta pantalla (CR-012).**
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/architecture/IMPLEMENTATION_GUIDELINES.md:228`, `docs/spec.md:316`.

### TASK-050: Frontend de administración: negocio, usuarios, plataforma y recuperación
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 4 / 6 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-001, RF-002, RF-026, RNF-011
- **Criterios:** AC-021, AC-027, AC-028, AC-037
- **Componentes:** CMP-002, CMP-003
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-007, TASK-014, TASK-013, TASK-046
- **Archivos esperados:** web/src/features/tenant/, web/src/features/users/, web/src/features/platform/, web/src/features/auth/recover/
- **Definición de hecho:** configuración del negocio (API-007/008): razón social, identificación, dirección/contactos, logo (PNG/JPG ≤2 MB, validación previa en cliente y error del servidor), color, días de vigencia, prefijos, impuestos por defecto, condiciones, habilitar conversión; usuarios (API-009/010/011) y enlace de recuperación de un solo uso (API-048); pantalla de `PLATFORM_ADMIN` (API-006/045: alta de tenant + primer Admin, activar/desactivar); `/recuperar` (API-003/004); errores por campo en español.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/architecture/API_CONTRACTS.md:182`.

### TASK-051: Frontend de catálogo y clientes
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 1 · **Tier 1 (P0)** · **Estimación:** 4 / 6 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-003, RF-004, RF-024
- **Criterios:** AC-019, AC-029, AC-030
- **Componentes:** CMP-004, CMP-005
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-012, TASK-013
- **Archivos esperados:** web/src/features/catalog/, web/src/features/customers/
- **Definición de hecho:** categorías, productos/servicios (referencia, descripción, unidad, precio, impuesto por defecto, activo/inactivo), impuestos (API-016–022); clientes (API-012–015) con nombre obligatorio e identificación opcional; error de unicidad visible; baja lógica (nunca borrado físico); inactivos no se ofrecen en el constructor.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:466`, `docs/spec.md:472`.

### TASK-052: Frontend de listado, búsqueda, detalle e historial de cotizaciones
- **Carril:** FE-2 (Constructor, detalle y acciones del ciclo) · **Owner:** frontend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 4 / 6 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-019, RF-020, RF-031
- **Criterios:** AC-014, AC-015
- **Componentes:** CMP-006, CMP-012
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-022, TASK-016
- **Archivos esperados:** web/src/features/quotes/list/, web/src/features/quotes/detail/
- **Definición de hecho:** listado paginado con filtros por número, cliente, vendedor, estado, rango de fechas y rango de valor (API-023) — cubre el reporte «por periodo, cliente, vendedor, estado y valor» del enunciado; detalle (API-025) con estado, totales, versiones y timeline (API-031); duplicar (API-040 con `Idempotency-Key`); Vendedor ve solo lo propio, Admin todo el tenant; **el detalle es la carcasa donde se montan TASK-032 y TASK-053**.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:376`.

### TASK-053: Frontend de acciones del ciclo: anular, respuesta manual, versionar, convertir
- **Carril:** FE-2 (Constructor, detalle y acciones del ciclo) · **Owner:** frontend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 4 / 6 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-014, RF-015, RF-016, RF-017, RF-021
- **Criterios:** AC-006, AC-009, AC-010, AC-011, AC-012, AC-016, AC-043
- **Componentes:** CMP-006, CMP-011
- **Dependencias:** TASK-052
- **Puede cerrarse solo después de:** TASK-020, TASK-021, TASK-028, TASK-024
- **Archivos esperados:** web/src/features/quotes/actions/
- **Definición de hecho:** anular con motivo obligatorio (API-027); registrar respuesta manual con canal, fecha y nota (API-034); nueva versión (API-030); convertir a pedido (API-035) solo si el tenant lo habilita; acciones habilitadas según estado y rol (ayuda de UX; el backend decide); `valid_until` mostrado en `-05:00`; doble clic/reintento no duplica (botón deshabilitado + `Idempotency-Key`); 409 y 412 se explican en español.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:329`, `docs/spec.md:388`.

### TASK-054: Frontend del portal público del cliente
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 2 · **Tier 1 (P0)** · **Estimación:** 4 / 6 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-009, RF-012, RF-013, RF-025
- **Criterios:** AC-007, AC-008, AC-011, AC-020
- **Componentes:** CMP-010
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-026, TASK-027
- **Archivos esperados:** web/src/features/public/ (rutas `/c/:token`)
- **Definición de hecho:** consulta de la cotización (API-041), descarga PDF (API-042), aceptar / rechazar con motivo / solicitar ajuste con comentario (API-043); estados vigente, vencida (solo lectura), reemplazada, anulada y token inválido con mensajes **neutrales** (sin revelar datos); aviso «vista aproximada»; mobile-first (360 px); `Referrer-Policy: no-referrer`; el token nunca se persiste ni va a analítica; sin cuenta.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:334`, `docs/architecture/API_CONTRACTS.md:363`.

### TASK-055: Frontend de pedidos
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 3 · **Tier 1 (P0)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-017, RF-018
- **Criterios:** AC-012, AC-013, AC-046
- **Componentes:** CMP-011
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-028
- **Archivos esperados:** web/src/features/orders/
- **Definición de hecho:** listado y detalle de pedidos (API-036/037) con número, snapshot y origen; si TASK-037 está disponible, cambio de estado (API-038 con `If-Match` e `Idempotency-Key`, motivo al cancelar) — **esa parte es Tier 2**.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:370`.

### TASK-057: Pruebas E2E, calidad de UI y guion de demo
- **Carril:** FE-2 (Constructor, detalle y acciones del ciclo) · **Owner:** frontend · **Ola:** 4 · **Tier 1 (P0)** · **Estimación:** 5.5 / 8 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-026, RNF-001, RNF-011, RNF-012
- **Criterios:** AC-004, AC-006, AC-008, AC-012, AC-021, AC-031, AC-043
- **Componentes:** CMP-001, CMP-006, CMP-010, CMP-011
- **Dependencias:** TASK-053, TASK-054, TASK-032
- **Puede cerrarse solo después de:** TASK-034, TASK-043
- **Archivos esperados:** web/e2e/, docs/demo.md
- **Definición de hecho:** Playwright contra staging/compose con el seed: (1) login → cliente → cotización → emitir → compartir → portal acepta → convertir → pedido; (2) rechazo/ajuste → nueva versión → reemplazo; (3) anulación e invalidación del enlace; (4) cross-tenant 404 desde UI; (5) portal a 360 px y navegación por teclado en formularios críticos; (6) Telegram sobre `FakeTelegram`: vincular cliente → enviar → botón Aceptar → `ACEPTADA` (y paso manual con bot real en `docs/demo.md`); `docs/demo.md` con guion de 10 min. Los E2E de cada slice se van escribiendo en G1/G2; esta tarea los consolida.
- **Contexto mínimo:** `docs/architecture/IMPLEMENTATION_GUIDELINES.md:304`, `docs/spec.md:551`.

### TASK-058: Frontend scaffold: Vite/React/TS, cliente generado, mocks MSW, i18n y componentes base
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 0 · **Tier 1 (P0)** · **Estimación:** 1.5 / 2.5 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RNF-006, RNF-011
- **Criterios:** AC-035
- **Componentes:** CMP-001, CMP-011
- **Dependencias:** —
- **Puede cerrarse solo después de:** TASK-001
- **Archivos esperados:** web/ (Vite + React 18 + TypeScript), web/src/api/ (cliente generado), web/src/mocks/ (MSW), web/src/i18n/es.ts, web/src/components/
- **Definición de hecho:** `npm run dev` funciona **desde el minuto 0 contra mocks MSW**; al cerrar TASK-001 se genera el cliente tipado desde `docs/api/openapi.yaml` (`npm run gen:api`) y los mocks salen de los ejemplos del contrato; proxy de desarrollo `/api` y `/public` → backend (cookies same-origin); manejo uniforme de `problem+json` (401/403/404/409/412/429) en español; componentes base (Button, Field, DataTable, StatusBadge, Money, Toast, ErrorBoundary); **todo texto en `es.ts` desde la primera línea** (RNF-006/AC-035); **el frontend nunca calcula dinero**. Es el punto de partida de todos los demás carriles FE.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/architecture/ARCHITECTURE.md:203`, `docs/architecture/API_CONTRACTS.md:24`.

### TASK-033: i18n, formatos y errores visibles
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 3 · **Tier 2 (P1 promovida)** · **Estimación:** 1 / 1.5 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RNF-006, RNF-011
- **Criterios:** AC-035
- **Componentes:** CMP-001, CMP-011
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** —
- **Archivos esperados:** web/src/i18n/es.ts, web/src/components/ErrorBoundary.tsx, tests/frontend/test_ac035_i18n.ts
- **Definición de hecho:** verificación (no construcción): TASK-030 ya externaliza textos; aquí se audita que no queden literales, formatos COP/fecha Colombia, navegación por teclado en formularios críticos y contraste; sin lógica de negocio en claves.
- **Contexto mínimo:** `docs/spec.md:502`, `docs/architecture/ARCHITECTURE_TRACEABILITY.md:76`.

### TASK-056: Frontend de conteos y auditoría
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 3 · **Tier 2 (P1 promovida)** · **Estimación:** 3 / 4 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** RF-022, RF-023
- **Criterios:** AC-017, AC-018
- **Componentes:** CMP-012
- **Dependencias:** TASK-058
- **Puede cerrarse solo después de:** TASK-038, TASK-029
- **Archivos esperados:** web/src/features/reports/, web/src/features/audit/
- **Definición de hecho:** conteos simples por periodo, cliente, vendedor y estado (API-039; pedidos separados; sin gráficos avanzados ni exportación CSV); tabla de auditoría solo para Admin (API-047) con filtros. Si hay recorte, se mantiene auditoría y se corta conteos.
- **Contexto mínimo:** `docs/api/openapi.yaml`, `docs/spec.md:394`.


### TASK-062: Frontend Telegram: vincular cliente y enviar cotización
- **Carril:** FE-1 (Base, administración, maestros, portal y pedidos) · **Owner:** frontend · **Ola:** 3 · **Tier 1 (P0, CR-012)** · **Estimación:** 2 / 3 h-eq (opt/prob)
- **Tipo:** frontend
- **Requisitos:** envío por canal (ver TASK-060), RF-011, RF-031
- **Criterios:** AC-TG-001, AC-TG-002, AC-TG-005
- **Componentes:** CMP-005, CMP-006, CMP-009
- **Dependencias:** TASK-051, TASK-032
- **Puede cerrarse solo después de:** TASK-060, TASK-061
- **Archivos esperados:** web/src/features/customers/TelegramLink.tsx, web/src/features/sharing/SendTelegram.tsx
- **Definición de hecho:** en la ficha del cliente: chip de estado de Telegram (`Sin vincular` / `Pendiente` / `Vinculado` / `Bloqueado`), botón «Vincular por Telegram» (API-049) que muestra el enlace una sola vez en un modal con «copiar» y consulta el estado cada 5 s mientras el modal está abierto, y «Desvincular» (API-050); en la pantalla de emisión de TASK-032: botón «Enviar por Telegram» (API-051, `Idempotency-Key` por intento, deshabilitado en vuelo) visible solo si `features.telegram_enabled` y el cliente está `LINKED`; si no, explica cómo vincular; errores `telegram_not_linked`, `telegram_delivery_failed` y `telegram_disabled` en español; el envío aparece en el historial de comparticiones como «Telegram · verificado» (distinto de «registrado por usuario, no verificado»); la respuesta del cliente por Telegram se ve en el detalle con canal «Telegram»; textos en `es.ts`; nunca se persiste el enlace.
- **Contexto mínimo:** `plan_telegram.md`, `docs/api/openapi.yaml`.

## Cuando vaya atrasado

Si tu carril está por debajo del 80 % del burn-down esperado (ver `plan.md` §5.3), avisa en `docs/status.md` y aplica el orden de recorte de `plan.md` §14: primero Tier 3, luego Tier 2. No recortes P0 sin CR-006. Telegram nunca se elimina: el recorte interno es `plan_telegram.md` §9.

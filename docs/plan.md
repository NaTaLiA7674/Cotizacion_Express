---
id: PLAN-001
spec_ref: SPEC-001 v0.3 FROZEN
arch_ref: ARCH-001 v1.0 PROPOSED
version: v0.4
supersedes: v0.3
status: PROPOSED
approved_by:
---

# Plan de implementación — Cotización Express (v0.4, ejecución por agentes en paralelo)

> **v0.4 (27-nov-2026, CR-012):** el enunciado exige compartir por Telegram y v0.3 lo había dejado como P2. Ahora **Telegram es P0 en versión mínima** (vincular cliente, enviar PDF, responder por botones): TASK-060…062, API-049…052 y el anexo `plan_telegram.md`, que forma parte de este plan.

## 1. Resumen ejecutivo y supuestos

- Fecha de referencia: **viernes 2026-11-27**. Entrega/demo: **jueves 2026-12-03**. Avance real: ninguno.
- **Causa raíz del problema de v0.2:** el plan dimensionaba la capacidad como *una persona · 6 h/día · 30 h totales* y concluía que el P0 «no cabe». Pero el proyecto se construye **con agentes** (especificación, arquitectura, planificación, backend, frontend y QA). La capacidad correcta no son 30 h de una persona sino **carriles paralelos de agentes** coordinados por un contrato de API congelado desde el primer día (ADR-007 ya prevé backend y frontend en paralelo).
- **Nuevo modelo:** 5 carriles de implementación (3 backend, 2 frontend) + 1 agente QA transversal; la persona humana revisa en gates, decide CR/VAL y no es el cuello de botella de producción. Las estimaciones se conservan en **horas-equivalentes humanas (h-eq)** y se convierten en tiempo con una **velocidad de carril** (h-eq por día de carril).
- **Alcance del MVP del 3-dic (baseline de esta versión):**
  - **Tier 1 = todo el P0** de la SPEC **más Telegram (CR-012)**, backend + frontend + E2E: **215.5 h-eq probables** (155.5 optimistas).
  - **Tier 2 = P1 que el enunciado del proyecto pide expresamente** (reportes/conteos, ciclo del pedido, internacionalización verificada, auditoría en UI): 12.5 h-eq. Se programan, pero son lo primero que se recorta. **No cambia la SPEC**: sigue siendo P1; solo se *programa* con capacidad.
  - **Tier 3 = P1 de evidencia** (privacidad, restauración completa, capacidad, revisión de seguridad): 11.0 h-eq; solo si sobra capacidad.
  - **P2 sigue excluido** (correo automático, notificaciones configurables, CSV, analítica avanzada). **Telegram deja de ser P2** (CR-012): integración mínima con bot en Tier 1 (TASK-060…062, +11 h-eq). Los atajos manuales de CR-011 se conservan como respaldo.
- **Resultado de la simulación (sección 5):** el Tier 1 termina el miércoles 2-dic EOD si **cada carril sostiene ≥ 14 h-eq por día de carril** (≈ 2,3× la referencia humana de 6 h/día); con 15 h-eq/día terminan también Tier 2 y casi todo Tier 3. **Esto es un supuesto a verificar en G0/G1, no una garantía**; por eso hay medición de velocidad, plan de recorte pre-acordado y gates diarios.
- **Calendario de carril** (días de carril): vie 27 = 1,0 · sáb 28 = 0,5 (mañana) · dom 29 = 0 (sin trabajo humano; los agentes pueden avanzar tareas autocontenidas como *bonus*, sin contarlo) · lun 30 = 1,0 · mar 1 = 1,0 · mié 2 = 1,0 · jue 3 = 0,5 (solo demo y correcciones). Acumulado al congelar el 2-dic: **4,5 días de carril**.
- `SPEC-001:48` no asume trabajo fuera de horario normal; se mantiene la desviación v0.2 (sábado mañana) y no se modifica la SPEC.
- `ARCH-001` sigue `PROPOSED`; este plan no cambia decisiones de arquitectura (solo ordena el trabajo). Los seis pendientes de `TASK-004` se conservan y ahora **bloquean explícitamente a `TASK-003`**.
- Reglas provisionales `CR-001..CR-005` siguen vigentes; se implementan detrás de un único punto de decisión en código para que cambiarlas cueste minutos.

## 2. Cambios respecto de v0.2

| # | Corrección | v0.2 | v0.3 |
|---|---|---|---|
| 1 | **Modelo de capacidad** | 1 persona, 30 h brutas, 22,5 h ejecutables; P0 «no cabe» | 5 carriles de agentes en paralelo; velocidad de carril medida en gates; P0 + Tier 2 programados hasta el 2-dic |
| 2 | **Frontend** subestimado y concentrado | 3 tareas (31 h) sin usuarios, plataforma, listado, versionado, anulación, pedidos, reportes, auditoría ni E2E | 13 tareas FE (≈ 69,5 h-eq) por flujo vertical, en 2 carriles, desde el día 1 sobre mocks del contrato |
| 3 | **Contrato code-first** | TASK-001 (contrato) antes de TASK-002 (scaffold) — imposible con Pydantic/FastAPI | TASK-002 → TASK-001; **TASK-008 y TASK-025 se absorben en TASK-001 (C0)**: un solo paso genera `openapi.yaml` de API-001…052 con stubs 501 |
| 4 | **Esquema de BD** | TASK-003 antes de cerrar TASK-004 → riesgo de migraciones extra | TASK-004 bloquea TASK-003; migración 0001 con **todas** las tablas |
| 5 | **Brechas funcionales** | Ninguna tarea cubría API-003/004 (recuperación), API-009–011 (usuarios explícitos), API-032 (PDF interno), logo en PDF | Nueva `TASK-046`; DoD de `TASK-007` y `TASK-019` ampliados |
| 6 | **Dependencias falsas** que alargaban el camino crítico | `011←010`, `015←011`, `017←016`, `019←018`, `026←025`, `034←032 (frontend)`, `036←034` | Reducidas a dependencias reales + «puede cerrarse solo después de» (ver sección 7) |
| 7 | **Auditoría al final** | `TASK-029` dependía de 011 y 026 (tarde) | `TASK-029` desde `TASK-005`; `AuditPort` existe desde `TASK-002` |
| 8 | **PDF bloqueante** | 018 esperaba al renderer real | 018 usa `PdfPort` con stub; 019 se integra sin bloquear |
| 9 | **P1 en baseline** | P1 fuera de todo cálculo | P1 clasificado en Tier 2 (requerido por el enunciado) y Tier 3; recorte ordenado |
| 10 | **CAP-001** | A/B/C con recomendación «extender fecha» | A′ (fecha mantenida con carriles + recorte pre-acordado) como recomendación; B y C quedan como contingencia |
| 11 | **Validación pegada** | Salida de `tools/check_plan.py` del modelo 30 h | Retirada (obsoleta). Se incluye la simulación v0.3 (sección 17) y la acción de actualizar el script en `TASK-041` |
| 12 | Erratas | Carácter extraño en «暴露»; `3-dic` mezclaba demo y E2E | Corregidas; E2E y guion de demo pasan a `TASK-057` (G4) |

### 2.1 Cambios v0.3 → v0.4 (CR-012, Telegram)

| # | Corrección | v0.3 | v0.4 |
|---|---|---|---|
| 1 | **Telegram** | P2 excluido; solo atajos `t.me/share` | P0 mínimo: bot único, vínculo cliente↔chat, envío de PDF con botones, respuesta del cliente por Telegram |
| 2 | **Contrato** | API-001…052 | API-001…052 (049…052 = Telegram) y `features.telegram_enabled` en API-005 |
| 3 | **Datos** | Migración 0001 sin tablas de canal | `telegram_customer_links`, `telegram_link_codes`, `telegram_deliveries`, `telegram_pending_inputs`, `telegram_state`; canal `TELEGRAM` |
| 4 | **Tareas** | 55 | 58: TASK-060, TASK-061 (BE-2), TASK-062 (FE-1) |
| 5 | **Carga** | Tier 1 = 204.5 h-eq | Tier 1 = 215.5 h-eq (BE-2 +8, FE-1 +3); BE-3 (camino crítico) no cambia |

## 3. Modelo de ejecución por carriles

### 3.1 Carriles

| Carril | Dueño | Foco | Tareas |
|---|---|---|---|
| BE-1 | backend | Plataforma, datos y operación | TASK-002, TASK-041, TASK-003, TASK-005, TASK-006, TASK-013, TASK-014, TASK-012, TASK-007, TASK-046, TASK-042, TASK-043, TASK-036, TASK-035, TASK-039, TASK-040 |
| BE-2 | backend | Núcleo de cotización | TASK-009, TASK-010, TASK-011, TASK-015, TASK-016, TASK-017, TASK-018, TASK-023, TASK-060, TASK-061, TASK-022, TASK-021 |
| BE-3 | backend | Contrato, PDF, enlace público y ciclo | TASK-004, TASK-001, TASK-008, TASK-025, TASK-029, TASK-019, TASK-026, TASK-024, TASK-020, TASK-027, TASK-028, TASK-034, TASK-037, TASK-038, TASK-044, TASK-045 |
| FE-1 | frontend | Base, administración, maestros, portal y pedidos | TASK-058, TASK-030, TASK-050, TASK-051, TASK-054, TASK-032, TASK-062, TASK-055, TASK-056, TASK-033 |
| FE-2 | frontend | Constructor, detalle y acciones del ciclo | TASK-031, TASK-052, TASK-053, TASK-057 |

- **QA** (agente transversal, sin tareas propias): ejecuta el checklist de cada gate, vigila que cada PR traiga su prueba `test_acNNN_*`, escribe pruebas faltantes de `TASK-034`/`TASK-057` en paralelo y mantiene `docs/quality/gates.md`.
- **Owner** (convención `agents/03-planning.md:27`): `contract|backend|infra|integration → backend`; `frontend → frontend`. Los carriles solo reparten trabajo dentro de cada owner.
- Si solo existe **un agente por área**, se ejecutan los carriles de esa área **en el orden de las colas** (sección 6): el orden respeta las dependencias; solo crece el tiempo de reloj.

### 3.2 Reglas de coordinación (obligatorias)

1. **Contrato primero.** `TASK-001` (C0) se ejecuta justo después de `TASK-002`. Cierra G0 con `docs/api/openapi.yaml` exportado. A partir de ahí el FE genera su cliente tipado y sus mocks (MSW) desde ese archivo y **no espera al backend**. Cambios al contrato: PR con etiqueta `contract-change`, el carril FE regenera cliente y CI falla si `openapi.yaml` no coincide con el exportado.
2. **Integración continua con el backend real.** Cada tarea FE se cierra solo después de probarse contra el backend real en staging/compose (columna «Cierra tras»). Los mocks sirven para avanzar, no para dar por terminado.
3. **Ramas cortas y un PR por tarea:** `task/TASK-0NN-slug`, rebase sobre `main` antes de PR, CI verde (`pytest`, build SPA, diff de OpenAPI). Merge a `main` al cerrar cada tarea; nada de ramas largas.
4. **Dueño único de esquema:** solo BE-1 crea migraciones. La migración 0001 trae todas las tablas; un carril que necesite una columna nueva abre issue a BE-1.
5. **Evitar conflictos de archivos:** `app/main.py` registra todos los routers una sola vez (TASK-001); cada tarea reemplaza solo el cuerpo de sus endpoints. Los archivos compartidos (`quotes.py`, `models.py`, `repositories.py`) pueden dividirse en archivos por endpoint/módulo (p. ej. `app/api/v1/quotes_issue.py`, `repositories/<modulo>.py` reexportado) sin cambiar la arquitectura.
6. **Definición de hecho** (`IMPLEMENTATION_GUIDELINES.md §16`): código + prueba que referencia el AC; contrato actualizado; sin secretos/tokens en logs; sin P2; trazabilidad al día. Para FE además: texto en `es.ts`, errores por campo, sin cálculo de dinero en cliente.
7. **Reporte diario** (anexar a `docs/status.md` al cerrar cada tarea y a las 18:00): tareas cerradas, h-eq cerradas, bloqueos, cambios de contrato. Es la fuente de la medición de velocidad (sección 5.3).
8. **Prohibiciones** (`IMPLEMENTATION_GUIDELINES.md §18`): sin `float` para dinero, sin token completo en respuestas idempotentes/auditoría/logs, sin mutar versiones emitidas, sin borrado físico, sin dependencias nuevas sin ADR, sin P2.
9. **Persona humana:** revisa y destraba en cada gate (ver sección 4), decide CR/VAL. Los carriles no esperan revisión para continuar con la siguiente tarea de su cola.
10. **Telegram (CR-012):** seguir `plan_telegram.md`. `TelegramPort` + `FakeTelegram` en CI; ninguna prueba automática llama a `api.telegram.org`; el token del bot solo por variable de entorno y nunca en logs; la respuesta del cliente pasa siempre por `PublicQuoteService.respond`.

## 4. Calendario por olas y gates

| Fecha | Días de carril | Ola | Foco |
|---|---:|---|---|
| vie 27-nov | 1,0 | 0 | Scaffold, **contrato C0**, esquema SQLite, `TenantContext`, `Money`, CI; FE sobre mocks |
| sáb 28-nov | 0,5 | 0→1 | Login/sesiones, catálogo, clientes, borradores, calculador (revisión humana de la mañana) |
| dom 29-nov | 0 | — | Sin trabajo humano; opcional: agentes avanzan tareas autocontenidas (no cuenta en el cálculo) |
| lun 30-nov | 1,0 | 1 | Slice 1 completo (G1); numeración; inicio de emisión y enlace público |
| mar 1-dic | 1,0 | 2 | Emisión + PDF + compartir + portal (G2); staging; acciones del ciclo FE |
| mié 2-dic | 1,0 | 3→4 | Ciclo completo, seguridad, latencia, backup (G3 a mediodía); E2E y Tier 2 (G4 EOD = congelación) |
| jue 3-dic | 0,5 | — | Solo demo, congelación y correcciones menores; sin funcionalidades nuevas |

### 4.1 Gates

| Gate | Fecha límite | Contenido (tareas) | Qué se demuestra |
|---|---|---|---|
| G0 | vie 27-nov EOD | TASK-001, TASK-002, TASK-003, TASK-004, TASK-005, TASK-008, TASK-009, TASK-025, TASK-041, TASK-058 | Contrato `openapi.yaml` exportado y congelado; scaffold BE con `/health` verde y CI verde; esquema SQLite completo migrado; `TenantContext` con prueba cross-tenant; `Money` y `Calculator` con AC-001; FE arranca sobre mocks. **Demo:** `GET /health`, `openapi.yaml` navegable, FE corriendo con MSW. |
| G1 | lun 30-nov EOD | TASK-006, TASK-007, TASK-010, TASK-011, TASK-012, TASK-013, TASK-014, TASK-015, TASK-016, TASK-017, TASK-029, TASK-030, TASK-031, TASK-046, TASK-050 | **Slice 1 — Preparar y cotizar:** login real, configuración del negocio, usuarios, catálogo, clientes, borrador con líneas y desglose calculado por el servidor, vista previa. **Demo:** Admin configura el negocio y crea un Vendedor; el Vendedor arma un borrador y ve los totales correctos (AC-001). |
| G2 | mar 1-dic EOD | TASK-018, TASK-019, TASK-023, TASK-024, TASK-026, TASK-027, TASK-032, TASK-042, TASK-043, TASK-051, TASK-052, TASK-054, TASK-060 | **Slice 2 — Emitir, compartir y responder:** emisión con número y PDF, enlace público, compartición registrada, portal del cliente (aceptar/rechazar/ajuste), vencimiento. **Demo:** emitir → copiar enlace → registrar compartición → el cliente acepta en el portal desde el celular; **vincular un cliente por Telegram (TASK-060)**. |
| G3 | mié 2-dic mediodía | TASK-020, TASK-021, TASK-022, TASK-028, TASK-034, TASK-035, TASK-036, TASK-053, TASK-055, TASK-061, TASK-062 | **Slice 3 — Ciclo completo y calidad:** respuesta manual, versionado, anulación, duplicado, conversión a pedido, auditoría, suite de seguridad/concurrencia, latencia, backup/restore, staging. **Demo:** flujo completo incluyendo rechazo → nueva versión → reemplazo, y pedido creado; **enviar la cotización por Telegram y que el cliente responda con los botones (TASK-061/062)**. |
| G4 | mié 2-dic EOD (congelación) | TASK-033, TASK-037, TASK-038, TASK-056, TASK-057 | **Release candidate:** E2E verde, Tier 2 integrado (estados de pedido, conteos, auditoría UI, i18n verificada), guion de demo, checklist de release P0 (`IMPLEMENTATION_GUIDELINES.md §17`). **Congelación de funcionalidades.** |

### 4.2 Revisión humana (disponibilidad real)

| Momento | Qué se revisa | Duración sugerida |
|---|---|---|
| vie 27 tarde | Contrato C0 (`openapi.yaml`), decisión CAP-001 y CR-011 | 20 min |
| sáb 28 mañana | Cola de PR, bloqueos, medición de velocidad G0 | 30–45 min |
| lun 30 mediodía | CR-001…005 y VAL-001/006 (reglas provisionales → decisión) y G1 | 30 min |
| mar 1 tarde | G2 y demo del slice 2 | 30 min |
| mié 2 mediodía y noche | G3, G4 y decisión de congelar | 45 min |
| jue 3 | Demo | — |

### 4.3 Gates de control de velocidad

Al cierre de cada gate se calcula `velocidad = h-eq cerradas del carril / días de carril transcurridos`. Se compara con la tabla 5.3: si algún carril va por debajo del **80 %** de lo esperado, se activa el plan de recorte (sección 14) en ese mismo gate, no después.

## 5. Capacidad, viabilidad y decisión CAP-001

### 5.1 Carga por carril (h-eq probables)

| Carril | Tier 1 | Tier 1+2 | Total (con Tier 3) |
|---|---:|---:|---:|
| BE-1 | 48.5 | 48.5 | 53.0 |
| BE-2 | 51.5 | 51.5 | 51.5 |
| BE-3 | 48.5 | 55.5 | 62.0 |
| FE-1 | 36.0 | 41.5 | 41.5 |
| FE-2 | 31.0 | 31.0 | 31.0 |
| **Total** | **215.5** | **228.0** | **239.0** |

Backend Tier 1: 148.5 h-eq · Frontend Tier 1: 67.0 h-eq. Optimistas: Tier 1 155.5 · Tier 2 9.0 · Tier 3 8.0. (v0.4: +11 h-eq por Telegram; la simulación 5.2 no se recalculó, el camino crítico de BE-3 no cambia.)

### 5.2 Simulación de calendario (dependencias reales + una cola por carril)

Cada carril trabaja su cola en orden, respetando «Depende de» (inicio) y «Cierra tras». Se usan las **horas probables**. Meta: Tier 1 ≤ **4,5 días de carril** (miércoles 2-dic EOD).

| Velocidad (h-eq/día de carril) | Termina Tier 1 | Termina Tier 1+2 | Termina todo |
|---:|---|---|---|
| 10 | 5.90 · después 3-dic | 6.45 · después 3-dic | 6.90 · después 3-dic |
| 12 | 4.92 · jue 3-dic | 5.39 · después 3-dic | 5.76 · después 3-dic |
| 14 | 4.23 · mié 2-dic | 4.64 · jue 3-dic | 4.94 · jue 3-dic |
| 15 | 3.95 · mié 2-dic | 4.33 · mié 2-dic | 4.62 · jue 3-dic |
| 18 | 3.30 · mar 1-dic | 3.63 · mié 2-dic | 3.86 · mié 2-dic |

Lectura: la velocidad **mínima** que cumple el 2-dic EOD para Tier 1 es **14 h-eq/día por carril**; con **15** también entra Tier 2 el 2-dic. A 12 h-eq/día el Tier 1 cierra ya avanzado el jueves 3-dic, sin margen para demo ni correcciones. A 10 h-eq/día no cabe y se aplica el recorte de la sección 14. Para referencia, una persona a 6 h/día por carril **no** alcanza (≈ 10 días de carril); por eso el plan v0.2 concluía que no cabía.

**Camino crítico (probable, ≈ 69 h-eq encadenadas):** `TASK-002 → 009 → 010 → 011 → 015 → 016 → 017 → 018 → 026 → 024 → 020 → 027 → 028 → 034 → 057`, con la cadena de cálculo/emisión (BE-2) y la de ciclo/enlace (BE-3) como cuellos de botella. El plan las acorta: PDF fuera del camino (stub), auditoría y numeración en paralelo, FE sobre mocks.

### 5.3 Burn-down esperado a 15 h-eq/día (h-eq cerradas por carril al cierre de cada gate)

| Gate | BE-1 | BE-2 | BE-3 | FE-1 | FE-2 |
|---|---:|---:|---:|---:|---:|
| G0 (≤ 1.0 días de carril) | 15.0 | 12.0 | 6.5 | 2.5 | 0.0 |
| G1 (≤ 2.5 días de carril) | 35.0 | 33.5 | 28.0 | 11.0 | 11.0 |
| G2 (≤ 3.5 días de carril) | 50.0 | 47.0 | 42.0 | 29.0 | 23.0 |
| G3 (≤ 4.0 días de carril) | 53.0 | 51.5 | 52.5 | 36.0 | 31.0 |
| G4 (≤ 4.5 días de carril) | 53.0 | 51.5 | 59.5 | 41.5 | 31.0 |

### 5.4 Decisión CAP-001 (reformulada)

| Escenario | Qué exige | Cabe | Riesgo |
|---|---|---|---|
| **A′. Mantener fecha con carriles paralelos (recomendado)** | ≥ 14 h-eq/día por carril sostenidos; gates diarios; recorte pre-acordado (sección 14) | Tier 1 completo el 2-dic; Tier 2 si ≥ 15 h-eq/día | Velocidad no verificada hasta G0/G1 |
| B. Mantener fecha y recortar por CR | Activar el recorte CR-006 (sección 14), incluido el recorte de P0 (`AC-007` refinado, `AC-015`) | Tier 1 casi completo | Pierde criterios P0 sin necesidad si A′ funciona |
| C. Extender fecha | Decisión del PO | Todo | Incumple la fecha del baseline |

- **Decisión solicitada hoy (27-nov 18:00):** confirmar **A′**. Es reversible: si en G0 o G1 la velocidad medida es < 12 h-eq/día, se pasa a B usando el orden de recorte de la sección 14 sin reabrir la discusión.
- Si el PO no responde a tiempo, **se ejecuta A′** (no altera SPEC ni arquitectura) y se reporta en cada gate.

## 6. Colas de trabajo por carril (arranque inmediato)

Cada cola está **ordenada**: la tarea N+1 empieza cuando termina la N y se cumplen sus dependencias. «Gate» indica la entrega en la que debe estar cerrada.

### BE-1 — Plataforma, datos y operación (backend)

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

### BE-2 — Núcleo de cotización (backend)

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

### BE-3 — Contrato, PDF, enlace público y ciclo (backend)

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

### FE-1 — Base, administración, maestros, portal y pedidos (frontend)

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

### FE-2 — Constructor, detalle y acciones del ciclo (frontend)

| # | Tarea | Qué entrega | Prob h-eq | Inicia tras | Cierra tras | Gate |
|---:|---|---|---:|---|---|---|
| 1 | TASK-031 | Frontend del constructor de cotizaciones | 11 | TASK-058 | TASK-016, TASK-019 | G1 |
| 2 | TASK-052 | Frontend de listado, búsqueda, detalle e historial de cotizaciones | 6 | TASK-058 | TASK-022, TASK-016 | G2 |
| 3 | TASK-053 | Frontend de acciones del ciclo: anular, respuesta manual, versionar, convertir | 6 | TASK-052 | TASK-020, TASK-021, TASK-028, TASK-024 | G3 |
| 4 | TASK-057 | Pruebas E2E, calidad de UI y guion de demo | 8 | TASK-053, TASK-054, TASK-032 | TASK-034, TASK-043 | G4 |

### Primeras acciones de hoy (viernes 27-nov)

| Carril | Empieza con | Resultado esperado a media tarde |
|---|---|---|
| BE-1 | `TASK-002` scaffold FastAPI (+ puertos de dominio) → `TASK-041` CI → `TASK-003` | `/health` verde y CI verde; migración con todas las tablas |
| BE-2 | `TASK-009` `Money`/`Calculator` (necesita solo el scaffold) → `TASK-010` | AC-001 exacto en pruebas unitarias |
| BE-3 | `TASK-004` cierre documental **y luego** `TASK-001` (C0) apenas exista el scaffold → `TASK-029` | `docs/api/openapi.yaml` exportado y congelado |
| FE-1 | `TASK-058` scaffold Vite/React + MSW; cuando salga C0, `npm run gen:api`; luego `TASK-030` | App con login contra mocks |
| FE-2 | `TASK-031` constructor sobre mocks (necesita solo el scaffold `TASK-058`) | Pantalla del constructor con líneas y desglose simulado |

## 7. Backlog y estimación

`h-eq` = horas-equivalentes humanas; **Depende de** = no puede iniciar antes; **Cierra tras** = puede avanzar con mocks/stubs pero no marcarse como hecha antes que esas tareas. Tier 1 = P0; Tier 2 = P1 promovida por el enunciado; Tier 3 = P1 de evidencia.

| Tarea | Prio | Tier | Carril | Owner | Ola | Opt | Prob | Depende de (inicio) | Cierra tras | 
|---|---|---|---|---|---:|---:|---:|---|---|
| TASK-002 | P0 | T1 | BE-1 | backend | 0 | 1.5 | 1.5 | — | — |
| TASK-041 | P0 | T1 | BE-1 | backend | 0 | 1 | 3 | TASK-002 | — |
| TASK-003 | P0 | T1 | BE-1 | backend | 0 | 3 | 3.5 | TASK-002, TASK-004 | — |
| TASK-005 | P0 | T1 | BE-1 | backend | 0 | 2.5 | 3 | TASK-003 | — |
| TASK-006 | P0 | T1 | BE-1 | backend | 1 | 3 | 4 | TASK-005 | — |
| TASK-013 | P0 | T1 | BE-1 | backend | 1 | 3 | 4 | TASK-005 | — |
| TASK-014 | P0 | T1 | BE-1 | backend | 1 | 2 | 2.5 | TASK-013 | — |
| TASK-012 | P0 | T1 | BE-1 | backend | 1 | 2 | 3 | TASK-005 | — |
| TASK-007 | P0 | T1 | BE-1 | backend | 1 | 3.5 | 5 | TASK-006 | — |
| TASK-046 | P0 | T1 | BE-1 | backend | 2 | 2 | 3 | TASK-006, TASK-007 | — |
| TASK-042 | P0 | T1 | BE-1 | backend | 2 | 1.5 | 2.5 | TASK-006 | TASK-013, TASK-012 |
| TASK-043 | P0 | T1 | BE-1 | backend | 2 | 2.5 | 4.5 | TASK-002, TASK-041 | — |
| TASK-036 | P0 | T1 | BE-1 | backend | 3 | 4 | 5 | TASK-043 | — |
| TASK-035 | P0 | T1 | BE-1 | backend | 3 | 2.5 | 4 | TASK-018, TASK-043 | — |
| TASK-009 | P0 | T1 | BE-2 | backend | 0 | 2 | 4 | TASK-002 | — |
| TASK-010 | P0 | T1 | BE-2 | backend | 1 | 3 | 4 | TASK-009 | — |
| TASK-011 | P0 | T1 | BE-2 | backend | 1 | 3 | 4 | TASK-003 | — |
| TASK-015 | P0 | T1 | BE-2 | backend | 1 | 3 | 4 | TASK-003 | — |
| TASK-016 | P0 | T1 | BE-2 | backend | 1 | 4 | 5.5 | TASK-010, TASK-015, TASK-005 | — |
| TASK-017 | P0 | T1 | BE-2 | backend | 1 | 2 | 2.5 | TASK-003, TASK-005 | — |
| TASK-018 | P0 | T1 | BE-2 | backend | 2 | 5 | 6.5 | TASK-016, TASK-017, TASK-014 | — |
| TASK-023 | P0 | T1 | BE-2 | backend | 2 | 2 | 3 | TASK-018 | — |
| TASK-022 | P0 | T1 | BE-2 | backend | 2 | 4 | 5 | TASK-011, TASK-016 | — |
| TASK-021 | P0 | T1 | BE-2 | backend | 3 | 4 | 5 | TASK-018, TASK-026 | — |
| TASK-060 | P0 | T1 | BE-2 | backend | 2 | 2.5 | 3.5 | TASK-005, TASK-012 | — |
| TASK-061 | P0 | T1 | BE-2 | backend | 3 | 3 | 4.5 | TASK-018, TASK-060 | TASK-024, TASK-027 |
| TASK-004 | P0 | T1 | BE-3 | backend | 0 | 1.5 | 1.5 | — | — |
| TASK-001 | P0 | T1 | BE-3 | backend | 0 | 3.5 | 5 | TASK-002 | — |
| TASK-008 | P0 | T1 | BE-3 | backend | 0 | 0 | 0 | TASK-001 | — |
| TASK-025 | P0 | T1 | BE-3 | backend | 0 | 0 | 0 | TASK-001 | — |
| TASK-029 | P0 | T1 | BE-3 | backend | 1 | 4 | 5 | TASK-005 | — |
| TASK-019 | P0 | T1 | BE-3 | backend | 2 | 6 | 7.5 | TASK-009, TASK-003 | — |
| TASK-026 | P0 | T1 | BE-3 | backend | 1 | 5 | 6.5 | TASK-005 | TASK-018 |
| TASK-024 | P0 | T1 | BE-3 | backend | 2 | 2 | 2.5 | TASK-018, TASK-026 | — |
| TASK-020 | P0 | T1 | BE-3 | backend | 3 | 2 | 2.5 | TASK-018, TASK-026 | — |
| TASK-027 | P0 | T1 | BE-3 | backend | 2 | 5 | 6.5 | TASK-023, TASK-026, TASK-024 | — |
| TASK-028 | P0 | T1 | BE-3 | backend | 3 | 4 | 5 | TASK-018, TASK-023, TASK-024 | — |
| TASK-034 | P0 | T1 | BE-3 | backend | 3 | 5 | 6.5 | TASK-029, TASK-027, TASK-028, TASK-021, TASK-020, TASK-024 | — |
| TASK-058 | P0 | T1 | FE-1 | frontend | 0 | 1.5 | 2.5 | — | TASK-001 |
| TASK-030 | P0 | T1 | FE-1 | frontend | 0 | 2 | 2.5 | TASK-058 | TASK-006 |
| TASK-050 | P0 | T1 | FE-1 | frontend | 1 | 4 | 6 | TASK-058 | TASK-007, TASK-014, TASK-013, TASK-046 |
| TASK-051 | P0 | T1 | FE-1 | frontend | 1 | 4 | 6 | TASK-058 | TASK-012, TASK-013 |
| TASK-054 | P0 | T1 | FE-1 | frontend | 2 | 4 | 6 | TASK-058 | TASK-026, TASK-027 |
| TASK-032 | P0 | T1 | FE-1 | frontend | 2 | 4 | 6 | TASK-031, TASK-052 | TASK-018, TASK-019, TASK-024, TASK-026 |
| TASK-055 | P0 | T1 | FE-1 | frontend | 3 | 3 | 4 | TASK-058 | TASK-028 |
| TASK-062 | P0 | T1 | FE-1 | frontend | 3 | 2 | 3 | TASK-051, TASK-032 | TASK-060, TASK-061 |
| TASK-031 | P0 | T1 | FE-2 | frontend | 1 | 8 | 11 | TASK-058 | TASK-016, TASK-019 |
| TASK-052 | P0 | T1 | FE-2 | frontend | 2 | 4 | 6 | TASK-058 | TASK-022, TASK-016 |
| TASK-053 | P0 | T1 | FE-2 | frontend | 3 | 4 | 6 | TASK-052 | TASK-020, TASK-021, TASK-028, TASK-024 |
| TASK-057 | P0 | T1 | FE-2 | frontend | 4 | 5.5 | 8 | TASK-053, TASK-054, TASK-032 | TASK-034, TASK-043 |
| TASK-037 | P1 | T2 | BE-3 | backend | 3 | 3 | 4 | TASK-028 | — |
| TASK-038 | P1 | T2 | BE-3 | backend | 3 | 2 | 3 | TASK-028 | — |
| TASK-056 | P1 | T2 | FE-1 | frontend | 3 | 3 | 4 | TASK-058 | TASK-038, TASK-029 |
| TASK-033 | P1 | T2 | FE-1 | frontend | 3 | 1 | 1.5 | TASK-058 | — |
| TASK-039 | P1 | T3 | BE-1 | backend | 4 | 1 | 1.5 | TASK-029 | — |
| TASK-040 | P1 | T3 | BE-1 | backend | 4 | 2 | 3 | TASK-036 | — |
| TASK-044 | P1 | T3 | BE-3 | backend | 4 | 3 | 4 | TASK-035 | — |
| TASK-045 | P1 | T3 | BE-3 | backend | 4 | 2 | 2.5 | TASK-034, TASK-043 | — |

Bases de estimación: se conservan las de v0.2 para backend (con rangos en 007, 018, 019, 026, 027, 036). Cambios: `TASK-001` absorbe 008 y 025 (3,5/5 h-eq); `TASK-019` +1 h por logo/API-032; `TASK-007` +1 h por API-009–011; `TASK-043` +0,5 h por Docker; `TASK-046` nueva. Frontend re-estimado por flujo (≈ 0,7× optimista sobre probable).

## 8. Tareas

Orden: Tier 1 backend, Tier 1 frontend, luego Tier 2 y Tier 3.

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

## 9. Trazabilidad AC → TASK → TEST

| AC | Prioridad | TASK | TEST |
|---|---|---|---|
| AC-001 | P0 | TASK-009, TASK-016, TASK-031 | `test_ac001_calculation` |
| AC-002 | P0 | TASK-010 | `test_ac002_proration` |
| AC-003 | P0 | TASK-009, TASK-016, TASK-019, TASK-031 | `test_ac003_additional_taxes` |
| AC-004 | P0 | TASK-018, TASK-019, TASK-024, TASK-032, TASK-057 | `test_ac004_emission_pdf` + E2E |
| AC-005 | P0 | TASK-017 | `test_ac005_numbering` |
| AC-006 | P0 | TASK-011, TASK-024, TASK-053 | `test_ac006_states` |
| AC-007 | P0/CR-004 | TASK-026, TASK-027, TASK-054 | `test_ac007_view_evidence` |
| AC-008 | P0 | TASK-027, TASK-054, TASK-057 | `test_ac008_portal_response` + E2E |
| AC-009 | P0 | TASK-028, TASK-053 | `test_ac009_manual_response` |
| AC-010 | P0 | TASK-021, TASK-053 | `test_ac010_versioning` |
| AC-011 | P0 | TASK-023, TASK-027, TASK-053, TASK-054 | `test_ac011_expiration` |
| AC-012 | P0 | TASK-028, TASK-053, TASK-055, TASK-057 | `test_ac012_conversion` + E2E |
| AC-013 | P1 | TASK-037, TASK-055 | `test_ac013_order_cycle` |
| AC-014 | P0 | TASK-022, TASK-052 | `test_ac014_search_history` |
| AC-015 | P0 | TASK-022, TASK-052 | `test_ac015_duplicate` |
| AC-016 | P0 | TASK-020, TASK-053 | `test_ac016_cancel` |
| AC-017 | P1 | TASK-038, TASK-056 | `test_ac017_counts` |
| AC-018 | P0 | TASK-011, TASK-029, TASK-056 | `test_ac018_audit` |
| AC-019 | P0 | TASK-012, TASK-013, TASK-051 | `test_ac019_soft_delete` |
| AC-020 | P0 | TASK-020, TASK-024, TASK-026, TASK-027, TASK-032, TASK-034, TASK-054 | `test_ac020_token` |
| AC-021 | P0 | TASK-002, TASK-006, TASK-029, TASK-030, TASK-034, TASK-041, TASK-043, TASK-046, TASK-050 | `test_ac021_security` |
| AC-022 | P1 | TASK-039 | `test_ac022_privacy_review` |
| AC-023 | P2 | — | Excluido |
| AC-024 | P2 | — | Excluido |
| AC-025 | P2 | — | Excluido |
| AC-026 | P1/gate operativo | TASK-036, TASK-040, TASK-043 | `test_ac026_restore` |
| AC-027 | P0 | TASK-003, TASK-004, TASK-007, TASK-014, TASK-042, TASK-050 | `test_ac027_tenant_config` |
| AC-028 | P0 | TASK-006, TASK-007, TASK-042, TASK-046, TASK-050 | `test_ac028_users_tenants` |
| AC-029 | P0 | TASK-013, TASK-042, TASK-051 | `test_ac029_catalog` |
| AC-030 | P0 | TASK-012, TASK-042, TASK-051 | `test_ac030_customers` |
| AC-031 | P0 | TASK-005, TASK-034, TASK-057 | `test_ac031_tenant_isolation` |
| AC-032 | P0 | TASK-035 | `test_ac032_latency` |
| AC-033 | P0 | TASK-018, TASK-019, TASK-032, TASK-036, TASK-043 | `test_ac033_pdf` |
| AC-034 | P1 | TASK-044 | `test_ac034_capacity` |
| AC-035 | P1 | TASK-058, TASK-033 | `test_ac035_i18n` |
| AC-036 | P1 | TASK-045 | `test_ac036_security_review` |
| AC-037 | P0 | TASK-007, TASK-030, TASK-034, TASK-050 | `test_ac037_permissions` |
| AC-038 | P0 | TASK-009, TASK-010, TASK-016, TASK-031 | `test_ac038_validation` |
| AC-039 | P0 | TASK-003, TASK-014, TASK-018, TASK-019 | `test_ac039_snapshot` |
| AC-040 | P2 | — | Excluido |
| AC-041 | P2 | — | Excluido |
| AC-042 | P2 | — | Excluido |
| AC-043 | P0 | TASK-011, TASK-015, TASK-021, TASK-028, TASK-034, TASK-041, TASK-053, TASK-057 | `test_ac043_concurrency` |
| AC-044 | P2 | — | Excluido |
| AC-045 | P2 | — | Excluido |
| AC-046 | P1 | TASK-037, TASK-055 | `test_ac046_order_transitions` |

Ningún AC P0 queda sin TASK ni TEST planificado. Las pruebas E2E de `TASK-057` complementan (no sustituyen) las `test_acNNN_*` del backend. `AC-034`, `AC-035` y `AC-036` siguen siendo P1.

## 9.1 Criterios de Telegram (CR-012, definidos en `plan_telegram.md` §8)

| AC | Prioridad | TASK | TEST |
|---|---|---|---|
| AC-TG-001 | P0/CR-012 | TASK-060, TASK-062 | `test_actg001_link` |
| AC-TG-002 | P0/CR-012 | TASK-061, TASK-062 | `test_actg002_send` + E2E |
| AC-TG-003 | P0/CR-012 | TASK-061 | `test_actg003_buttons` + E2E |
| AC-TG-004 | P0/CR-012 | TASK-060, TASK-061 | `test_actg004_secrets` |
| AC-TG-005 | P0/CR-012 | TASK-060, TASK-062 | `test_actg005_blocked_unlink` |

## 10. Riesgos con exposición ≥ 4 y mitigación

| Riesgo | Exp. | Tarea/acción |
|---|---:|---|
| PLAN-RISK-001 | 8 | Velocidad de carril < 14 h-eq/día: medición en G0/G1, gates diarios, recorte pre-acordado (sec. 14), escenarios B/C |
| PLAN-RISK-002 | 6 | Conflictos de merge y deriva de contrato entre 5 carriles: contrato congelado en G0, PR cortos, diff de OpenAPI en CI, dueño único de migraciones |
| PLAN-RISK-003 | 6 | Integración FE↔BE tardía: «Cierra tras» obliga a probar contra backend real; E2E por slice (TASK-057 consolida) |
| PLAN-RISK-004 | 4 | Revisión humana como cuello de botella: carriles no esperan revisión; ventanas fijas (sec. 4.2) |
| RISK-001 | 9 | TASK-004, TASK-021; CR-001 con decisión el 30-nov 12:00 (regla provisional en un único punto del código) |
| RISK-002 | 6 | TASK-024, TASK-035; CR-002 |
| RISK-003 | 6 | TASK-026, TASK-027; CR-003 |
| RISK-004 | 4 | TASK-027, TASK-054; CR-004 |
| RISK-005 | 6 | TASK-003, TASK-017, TASK-035 |
| RISK-007 | 6 | TASK-026, TASK-029, TASK-043 |
| RISK-008 | 6 | TASK-005, TASK-034 |
| RISK-009 | 4 | TASK-013, TASK-019 |
| RISK-010 | 4 | TASK-035 checklist anti-P2 |
| RISK-011 | 6 | TASK-035 |
| RISK-012 | 6 | TASK-036, TASK-040 |
| RISK-013 | 4 | TASK-039, lenguaje no legal |
| RISK-014 | 4 | TASK-002, TASK-041, checklist |
| RISK-015 | 4 | TASK-001, TASK-058, TASK-030…TASK-057 |
| RISK-018 | 6 | TASK-015, TASK-024, TASK-034 |
| RISK-019 | 4 | TASK-024, TASK-026, TASK-032, TASK-054 |
| RISK-020 | 6 | TASK-006, TASK-046 |
| RISK-021 | 4 | TASK-014, TASK-016, TASK-018 |

## 11. Pruebas de seguridad incluidas
| Prueba obligatoria | TASK |
|---|---|
| 6 logins fallidos → 429 sin bloqueo permanente | TASK-006, TASK-034 |
| PATCH sin CSRF → 403 | TASK-006, TASK-034 |
| Vendedor lee otro tenant → 404 | TASK-005, TASK-034 |
| Vendedor lee cotización de otro vendedor del mismo tenant → 404 | TASK-007, TASK-034 |
| Token modificado → 404 neutral | TASK-026, TASK-034 |
| Token expirado: lectura 200, acción 409 | TASK-026, TASK-027, TASK-034 |
| Token revocado tras anulación → 404 | TASK-020, TASK-034 |
| Reintento de compartir con misma clave → mismo `token_prefix`, sin URL | TASK-015, TASK-024, TASK-034 |
| API-033 devuelve URL; API-029 y caché no | TASK-015, TASK-024, TASK-034 |
| `/c/<token>` redactado en proxy y Uvicorn | TASK-029, TASK-043, TASK-034 |
| Token perdido: API-033 rota y antiguo 404 | TASK-026, TASK-034 |
| Doble conversión → 201 y 409 | TASK-028, TASK-034 |
| Log de login sin password | TASK-006, TASK-034 |
| Pantalla de portal no filtra datos con token inválido/expirado/revocado | TASK-054, TASK-057 |
| Recuperación de contraseña: reset revoca sesiones y token es de un solo uso | TASK-046, TASK-034 |

## 12. Decisiones y validaciones con deadline

| ID | Decisión/validación | Responsable | Deadline | Regla provisional (vigente) |
|---|---|---|---|---|
| CAP-001 | Confirmar escenario **A′** (fecha mantenida, carriles paralelos) | Product Owner | 27-nov 18:00 | Si no hay respuesta: se ejecuta A′ y se reporta en cada gate |
| CR-001 | Reemplazo al emitir vs al compartir | Product Owner | 30-nov 12:00 | Reemplazo al pasar a `ENVIADA` |
| CR-002 | RNF-002 ≤1 s vs AC-032 500/200 ms | Product Owner + Arquitecto | 30-nov 12:00 | 500 ms / 200 ms |
| CR-003 | 24 h vs 30 días de lectura | Product Owner | 30-nov 12:00 | 30 días lectura, acciones hasta `valid_until` |
| CR-004 | AC-007 P0 o P1 | Product Owner | 30-nov 12:00 | Vista básica incluida, sin bloquear P0 |
| CR-005 | Reemplazo de `ACEPTADA|CONVERTIDA` | Product Owner | 30-nov 12:00 | No reemplazar; registrar `replacement_skipped_reason` |
| CR-006 | **Orden de recorte pre-acordado** (sección 14) | Product Owner | 28-nov 12:00 | Solo se activa si la velocidad medida en G0/G1 < 12 h-eq/día |
| CR-011 | Atajos de compartición manual `mailto:`/`wa.me`/`t.me/share` en la UI (sin bot, sin envío automático) | Product Owner | 28-nov 12:00 | **Incluidos** (solo FE, ≈ 0,5 h-eq) como respaldo; Telegram integrado → ver CR-012 |
| CR-012 | **Promover Telegram (bot) de P2 a P0** por requisito explícito del enunciado: vincular cliente, enviar PDF y responder por botones (`plan_telegram.md`) | Product Owner | 27-nov (hoy) | **Aprobado** por el solicitante — 11 h-eq (TASK-060…062); recorte interno en `plan_telegram.md` §9 |
| VAL-001 | Fórmula de impuestos/descuentos | Usuaria/negocio | 30-nov 12:00 | Casos AC-001–003 |
| VAL-003 | Dataset/carga real | Planning/QA | 1-dic 12:00 | 10 tenants/50 usuarios/20 concurrentes |
| VAL-004 | Aviso de privacidad | Negocio/jurídico | 2-dic 12:00 | Sin declaración legal |
| VAL-005 | Capacidad/corte P1 | Usuaria/Planning | Resuelto por tiers | Tier 2 y 3 se recortan primero |
| VAL-006 | Campos/diseño PDF | Usuaria/negocio | 30-nov 12:00 | Plantilla Helvetica simple con logo/color |

Retirados de v0.2: CR-007…CR-010 (postergar PDF, reducir SPA, simplificar despliegue, reducir validación AC-021/AC-043). Con el modelo de carriles no se proponen recortes de seguridad ni de PDF; el único recorte previsto es el de la sección 14.

## 13. Camino crítico

`TASK-002 → 009 → 010 → 011 → 015 → 016 → 017 → 018 → 026 → 024 → 020 → 027 → 028 → 034 → 057` (≈ 69,5 h-eq; incluye el orden de cola de BE-2)

- Frontend: `TASK-058 → TASK-031 → TASK-052 → TASK-032 / TASK-053 → TASK-057`, ejecutado sobre mocks y cerrado contra el backend real.
- Corrección de dependencias de v0.2 mantenida: `TASK-020`, `TASK-021`, `TASK-024` cierran después de `TASK-026`.
- Si aparece `database is locked` → `BEGIN IMMEDIATE`, transacciones cortas y medición `AC-032`; no ampliar alcance.
- Si latencia > 500 ms → optimizar índices antes de añadir funcionalidad.
- Si un AC P2 aparece en un PR → rechazar y documentar.

## 14. Plan de recorte (pre-acordado, solo si la velocidad lo exige)

Se activa en el primer gate donde algún carril está por debajo del 80 % del burn-down esperado (sección 5.3) **o** la velocidad medida es < 12 h-eq/día. Orden fijo, sin discusión nueva:

1. **Tier 3** completo (`TASK-039`, `040`, `044`, `045`): se documenta como pendiente.
2. **Tier 2** en este orden: `TASK-056` (conteos; mantener auditoría), cambio de estado de pedidos en `TASK-055`/`TASK-037`, `TASK-038`, `TASK-033`.
3. Con aprobación del PO vía **CR-006** (única modificación de P0 prevista): refinamiento de vista de `AC-007` (bots) → contador básico; `AC-015` (duplicar).
4. Si aun así G2 (mar 1-dic EOD) no está verde: la demo del 3-dic muestra lo verde y se rotula como avance parcial; escenario C.

No se recortan: aislamiento de tenants, cálculo, numeración, snapshot, emisión/PDF, enlace público, respuesta, anulación, auditoría, seguridad, idempotencia ni el envío por Telegram (mínimo: PDF + enlace al portal, `plan_telegram.md` §9).

Otras reglas:
- Si al `30-nov 12:00` no hay decisión CR-001…005, se aplican las reglas provisionales como definitivas para la construcción.
- Si al `1-dic 18:00` no hay contrato, emisión y enlace verdes, se reduce la demo a lo programado y verde.

## 15. Exclusiones explícitas

- P2 excluido (salvo la parte de Telegram promovida por CR-012; el agente de planificación confirma en `docs/spec.md` qué RF/AC corresponden): `RF-010`, `RF-028`, `RF-030`, `RF-032`, `AC-023`, `AC-024`, `AC-025`, `AC-040`, `AC-041`, `AC-042`, `AC-044`, `AC-045`.
- No se implementan correo automático, notificaciones al vendedor por Telegram, bot por tenant, notificaciones configurables, exportación CSV, analítica avanzada, supresión/anonimización automatizada ni detección avanzada de bots.
- **Telegram (CR-012):** el enunciado pide compartir «mediante Telegram y otros medios». La SPEC congelada lo difería a P2; **CR-012 lo promueve a P0 mínimo** (`plan_telegram.md`). Los atajos `t.me/share`, `wa.me` y `mailto:` (CR-011) siguen como respaldo manual, no como integración.
- No se añaden endpoints fuera de `API-001`–`API-052` (API-049…052 = Telegram, CR-012).
- No se declara cumplimiento legal de Ley 1581 ni se certifica privacidad.

## 16. Desviaciones

1. El baseline empieza el `27-nov` (fecha de referencia); no se reutiliza el cronograma v0.1.
2. Sábado mañana = 0,5 día de carril; `3-dic` = 0,5 día de carril (demo y correcciones). Se registran y no modifican SPEC.
3. `SPEC-001:48` no contempla trabajo en fin de semana; se mantiene la contradicción documentada. El domingo no cuenta capacidad.
4. Contrato code-first desde Pydantic; `docs/api/openapi.yaml` se genera, no se escribe a mano.
5. **Capacidad por carriles de agentes** en lugar de una persona; velocidad objetivo de 14–15 h-eq/día por carril es un **supuesto no verificado** que se mide en G0/G1.
6. Tier 2 (P1 promovida) se programa dentro del baseline por requerimiento del enunciado; la clasificación P1 de la SPEC no cambia.
7. `TASK-008` y `TASK-025` se absorben en `TASK-001`; se conservan los IDs.
9. **CR-012:** Telegram pasa de P2 a P0 contra SPEC-001 FROZEN. La SPEC no se reescribe: `plan_telegram.md` es su delta y TASK-004 lo registra en la documentación de arquitectura.
8. `TASK-046` es nueva (brecha detectada); `TASK-050`…`TASK-058` son nuevas y dividen el frontend (`TASK-058` = scaffold separado de `TASK-030`).

## 17. Validación del plan v0.3

**Ejecutado en el entorno de planificación el 2026-11-27 (simulación propia sobre las tablas de este documento):**

- Tareas: 58 (50 Tier 1, 4 Tier 2, 4 Tier 3); sin ciclos de dependencias; todas las dependencias existen; cada tarea está en exactamente una cola.
- Todo AC P0 tiene al menos una TASK y un TEST (sección 9).
- Gates con 15 h-eq/día: G0 ✔ · G1 ✔ · G2 ✔ · G3 ✔ · G4 ✔. Con 12 h-eq/día: G0 se cumple y G1 ya se atrasa (ver sección 5.2).
- Totales: Tier 1 = 215.5 h-eq probables (155.5 optimistas); Tier 2 = 12.5; Tier 3 = 11.0. **v0.4:** cifras de 5.1/5.3 actualizadas a mano por CR-012; la simulación de 5.2 y la de esta sección no se re-ejecutaron.

**Pendiente de ejecutar en el repositorio (no se ejecutó aquí; los scripts no están disponibles):**

```powershell
& ".\.venv\Scripts\python.exe" tools/agent.py validate plan
& ".\.venv\Scripts\python.exe" tools/agent.py validate spec architecture plan
```

`tools/check_plan.py` valida el modelo v0.2 (30 h) y **fallará** con este plan hasta que `TASK-041` lo actualice al modelo por carriles; mientras tanto no debe usarse como criterio de aceptación de v0.3. Los hallazgos preexistentes de `SPEC` no se atribuyen a este plan.

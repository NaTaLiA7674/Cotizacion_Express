# Estado de ejecuciÃ³n â€” CotizaciÃ³n Express

- Fecha de inicio: 2026-11-27
- Entrega: 2026-12-03
- CongelaciÃ³n de funcionalidades: 2026-12-02 EOD
- Plan vigente: `docs/plan.md` v0.4
- EjecuciÃ³n: un agente de backend y un agente de frontend; los carriles de cada Ã¡rea se ejecutan en orden segÃºn `docs/plan.md` Â§6.
- Proyecto: carpeta separada `cotizacion-express`, hermana de `agentes`.

## Arranque

| Ãrea | Carriles | Primera tarea |
|---|---|---|
| Backend | BE-1 â†’ BE-2 â†’ BE-3, respetando dependencias | TASK-002 Scaffold FastAPI y healthcheck |
| Frontend | FE-1 â†’ FE-2, respetando dependencias | TASK-058 Scaffold Vite/React/TS + MSW |

## Reporting

Cada agente anexa aquÃ­: tareas cerradas, h-eq cerradas, bloqueos y cambios de contrato.

## Frontend

- Estado: implementacion frontend completada y validada contra backend real; demo manual OK y E2E 4/4 con `E2E_BASE_URL=http://127.0.0.1:5173`.
- Implementadas con mocks (no cerradas): TASK-058, TASK-030, TASK-050, TASK-051, TASK-054, TASK-032, TASK-062, TASK-055, TASK-056, TASK-033, TASK-031, TASK-052, TASK-053, TASK-057.
- Verificacion: `npm --prefix web run test` 7 archivos/20 pruebas OK; `npm --prefix web run build` OK con warning no bloqueante de chunk >500 kB; `npm --prefix web run test:e2e` 4/4 OK.
- h-eq cerradas: 0 (sin commits ni PRs formales; trabajo verificado en workspace).
- Bloqueos: ninguno técnico para G4; pendiente ejecutar el checklist de release P0 y la documentación de operación.
- Cambios de contrato/ADR: `docs/issues/contract-change-telegram-cr012.md`, `docs/issues/spec-question-cr012-telegram-priority.md`, `docs/adr/FE-ADR-001-msw-mocks.md` ... `docs/adr/FE-ADR-005-playwright-e2e.md`.

## Backend
- Estado: backend completo implementado en workspace; carriles BE-1, BE-2 y BE-3 cubiertos sin commits ni PRs.
- Tareas cerradas: scaffold FastAPI/Alembic, seguridad/tenant/auth, catálogo/clientes, cálculo/cotizaciones/PDF, enlace público/compartición/respuestas, pedidos/reportes/auditoría, Telegram mínimo (API-049…052), CI, seed y documentación v1.1.
- Verificación: `compileall -q app scripts tools tests` OK; `pytest -q` 14 pruebas OK; `alembic upgrade head` y `alembic check` OK; `scripts/export_openapi.py` regeneró 52 `operationId`; `scripts/ci_checks.py` 0 hallazgos; `tools/check_plan.py` OK.
- Semilla: `scripts/seed.py` ejecutado dos veces sobre `DB_PATH` temporal con resultado idempotente (2 tenants, 2 cotizaciones).
- Frontend verificado en el mismo workspace: `npm ci` OK con warnings de engine/auditoría no bloqueantes; `npm run test` 6 archivos/15 pruebas OK; `npm run build` OK con warning de chunk >500 kB.
- h-eq cerradas: 0 (sin commits ni PRs formales; trabajo verificado en workspace).
- Bloqueos: ninguno técnico; CR-012 aprobado por el solicitante; pendiente checklist de release G4. No se aplicó `npm audit fix --force` por ser breaking/out of scope.
- Cambios de contrato/ADR: `docs/issues/spec-question-telegram-cr012.md`, `docs/issues/contract-change-telegram-cr012.md`, `docs/architecture/*` v1.1, `docs/adr/ADR-012-telegram-httpx.md` … `docs/adr/ADR-017-pydantic-settings.md`, `docs/api/openapi.yaml`, `docs/seed.md`.
- Verificación del orquestador (2026-11-27): backend `pytest` 14 OK y plan v0.4 OK; frontend Vitest 15/15 y build OK; `docs/api/openapi.yaml` presente con 52 `operationId`; E2E siguen omitidos sin `E2E_BASE_URL`.
- Corrección 2026-11-27: `GET /api/v1/categories` y `GET /api/v1/taxes` devolvían 500 porque el servicio filtraba `deleted_at` y el modelo/migración inicial no creaban esa columna; se añadió la columna al modelo, la migración `0002_catalog_soft_delete.py` y una prueba de regresión.
- Corrección 2026-11-27: `QuoteVersionView` no devolvía `lines`, por lo que el detalle mostraba los ítems vacíos; se añadió `lines` al contrato, se persistió `valid_until` en borradores y se evitó mostrar el UUID como número de cotización. La auditoría resuelve el ID de usuario a nombre.
- Corrección 2026-11-27: el historial mostraba `issue_date` como si fuera `created_at` y caía un día por zona horaria; `QuoteVersionView` ahora expone `created_at`/`updated_at` y la tabla añade la columna `Evento` con la fecha de transición de estado.
- Corrección 2026-11-27: `GET /api/v1/quotes/{id}/pdf` devolvía 500 porque `QuoteService.pdf` estaba sombreado por el atributo `self.pdf`; se renombró a `self.pdf_port` y se añadió prueba de descarga `API-032`.
- Corrección 2026-11-27: el renderer mostraba `None`, fechas ISO y diccionarios de dinero en el PDF; ahora formatea contacto, `%d/%m/%Y` Bogotá y `$ 290.000,00 COP`. Los 3 PDF ya generados en la BD local se regeneraron desde sus snapshots.
- Corrección 2026-11-27: `issue()` ahora respeta `valid_until` guardado en el borrador cuando la request de emisión no envía uno.
- Corrección 2026-11-27: `PUBLIC_BASE_URL` apuntaba al backend `:8000`, por lo que `/c/{token}` daba 404; ahora apunta al SPA `:5173` en `.env` local y `.env.example`, con prueba de regresión.
- Corrección 2026-11-27: regenerar el enlace público devolvía 500 por `UNIQUE constraint failed: audit_logs.id`; los IDs de auditoría ahora son UUID y hay prueba de regeneración múltiple.
- Ajuste UX 2026-11-27: el enlace se crea `DISABLED` por contrato y se habilita con API-029; la pantalla ahora lo indica y el botón dice «Registrar envío» porque no envía correo automáticamente.
- Corrección 2026-11-27: responder desde el portal devolvía 400 `Idempotency-Key obligatoria` porque el cliente la omitía en peticiones `public`; ahora se envía también en mutaciones públicas, sin CSRF.
- Corrección 2026-11-27: aceptar no crea pedido automáticamente; faltaba el botón «Convertir a pedido» (API-035) en la UI. Se añadió acción, adaptador y handler mock; el listado de pedidos ahora incluye cliente, cotización de origen y fecha.
- Corrección 2026-11-27: el cliente seguía `PENDING` tras `/start` porque `TELEGRAM_MODE=polling` no tenía worker que consumiera `getUpdates`; se añadió polling en el lifespan con offset persistido en `telegram_state`, se corrigió el upsert SQLite de `telegram_customer_links` y se alineó `TELEGRAM_BOT_USERNAME=Cotizacion_express_bot` con `getMe`. Hay prueba de regresión y `pytest -q` 16/16 OK.
- Corrección 2026-11-27: «Enviar por Telegram» devolvía 412 porque el adaptador confundía `version_number` (versión comercial) con `version` (concurrencia optimista para `If-Match`) y, además, la UI reutilizaba una versión vieja; `sendQuoteTelegram` ahora refresca `getQuote` y `adaptQuote` usa `version` para `If-Match`, exponiendo `version_number` solo para mostrar. El botón se deshabilita si la cotización no está `EMITIDA`. Vitest 20/20 y build OK.
- E2E real 2026-11-27: corregida sintaxis de `web/e2e/frontend.spec.ts` (`test(name, async …)`), credenciales `admin@alfa.test` / `demo1234` y locator exacto de `Emitida`. Chromium instalado; con `$env:E2E_BASE_URL="http://127.0.0.1:5173"` los 4 E2E pasan contra backend real.
- Gate G4 2026-11-27: demo manual OK, E2E verde y CR-012 aprobado por el solicitante. Siguiente paso: checklist de release P0 (`IMPLEMENTATION_GUIDELINES.md §17`), evidencia de backup/HTTPS/roles/auditoría y congelación de funcionalidades; sin commits ni PRs salvo instrucción explícita.

## Change `complete-cotizacion-express`

- Inicio 2026-11-30: implementación de las capacidades pendientes para cumplimiento total del enunciado y del modelo Telegram-first.
- Dependencia externa: la tarea 1.1 requiere aprobación de Producto para SPEC v0.4 y los ADR que autorizan Telegram-first y el cambio de estados de pedido; las fases 5 y 6 permanecen bloqueadas hasta esa confirmación.
- Contrato congelado: `python scripts/export_openapi.py` con `PUBLIC_BASE_URL=http://127.0.0.1:8000`; `docs/api/openapi.yaml` conserva 52 `operationId` únicos y sin diferencias.
- Backup previo: `var/backups/cotizacion_express_20261130_104258.db`, creado con la API de backup de SQLite sobre `var/cotizacion_express.db`.
- Rollback de la migración 0003:
  1. Detener Uvicorn, workers y tareas programadas.
  2. Preservar el estado actual, incluidos `-wal`/`-shm` si existen: `Copy-Item var\cotizacion_express.db var\backups\cotizacion_express_antes_rollback.db -Force`.
  3. Rollback lógico: `alembic downgrade 0002` y verificar con `alembic current`.
  4. Restauración física si aplica: eliminar `var\cotizacion_express.db-wal` y `var\cotizacion_express.db-shm`, copiar el backup sobre `var\cotizacion_express.db` y ejecutar `alembic upgrade head`.

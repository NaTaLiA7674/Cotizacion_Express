---
architecture_id: ARCH-001
titulo: Arquitectura de Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
version: 1.1
estado: PROPOSED
fecha: 2026-11-27
owner: Architecture Agent
---

# Arquitectura — Cotización Express (ARCH-001)

## 0. Changelog v1.1

- CR-012: Telegram mínimo se implementa en P0 operativo sin modificar `SPEC-001 v0.3 FROZEN`; el bot es único de plataforma y las pruebas usan `FakeTelegram`.
- Se formalizan `telegram_customer_links`, `telegram_link_codes`, `telegram_deliveries`, `telegram_pending_inputs` y `telegram_state`, además del canal `TELEGRAM`.
- Se documentan API-049…052, `features.telegram_enabled`, `global_discount_bp` y `replacement_skipped_reason`.
- La matriz de errores usa `404` para cross-tenant; el rate limit público se aplica por bucket de IP.

## 1. Resumen ejecutivo

Cotización Express se implementará como un **monolito modular** con frontend SPA separado y SQLite WAL como persistencia del MVP. La arquitectura satisface `SPEC-001 v0.3 FROZEN` para una entrega funcional antes del **3 de diciembre de 2026**.

Prioridades:

- **P0**: configuración del tenant, usuarios/tenants, catálogo, clientes, constructor y cálculo, emisión con numeración/PDF, enlace público y compartición manual, respuestas, vigencia/anulación, versionado/reemplazo, conversión a pedido, consulta/historial, auditoría, seguridad y concurrencia (`AC-001`–`012`, `014`–`016`, `018`–`021`, `027`–`033`, `037`–`039`, `043`).
- **P1**: vista aproximada, ciclo del pedido, conteos simples, revisión de privacidad, restauración probada, capacidad básica, revisión de i18n y seguridad (`AC-007`, `013`, `017`, `022`, `026`, `034`–`036`, `046`). Se incluyen solo si no retrasan P0.
- **P2 fuera de alcance**: correo automático, notificaciones configurables, reportes avanzados y exportación CSV, supresión/anonimización automatizada (`RF-028`, `RF-030`, `RF-032`, `AC-023`–`025`, `AC-040`–`042`, `AC-044`–`045`).
- **CR-012**: Telegram mínimo se trata como P0 operativo (`RF-010`, `TASK-060`…`062`, API-049…052) sin cambiar la SPEC congelada.

No se modifica la SPEC. Las contradicciones detectadas se registran como `CR-001`…`CR-004` y `CR-012` en la sección 29.

## 2. Objetivos arquitectónicos

| ID | Objetivo | Origen | DRVs |
|---|---|---|---|
| AOG-001 | Entregar P0 completo en la fecha objetivo | CON-001 | DRV-006 |
| AOG-002 | Aislar tenants en todas las vías | RF-009, RF-025, RNF-001, BR-001, AC-031 | DRV-001, DRV-005 |
| AOG-003 | Congelar snapshot y PDF por versión emitida | RF-007, RF-008, RF-015, BR-002/003/008/009, AC-004/005/010/039 | DRV-002, DRV-010 |
| AOG-004 | Calcular con reglas deterministas y sin totales negativos | RF-005/006, BR-004/017, AC-001/002/003/038 | DRV-003 |
| AOG-005 | Evitar duplicados ante reintentos y concurrencia | RF-017/021, BR-021, RNF-012, AC-012/043 | DRV-004 |
| AOG-006 | Proteger token público y secretos | RF-009/025/026, RNF-007/008, BR-013, AC-020/021/036 | DRV-005 |
| AOG-007 | Conservar auditoría y soportar restauración | RF-023/027/029, RNF-005/008/009, AC-018/019/026 | DRV-008 |
| AOG-008 | Ser verificable y defendible con pruebas por AC | RNF-011/012, AC-032/034/037 | DRV-007, DRV-009 |

## 3. Restricciones

| ID | Restricción | Impacto |
|---|---|---|
| CON-001 | Entrega antes del 03-12-2026 | P0 primero; P1 condicionado; P2 excluido |
| CON-002 | SPEC `v0.3 FROZEN` ratificada | No se cambian reglas sin Change Request |
| CON-003 | COP, 2 decimales, `America/Bogota`, español | No i18n real ni multimoneda |
| CON-004 | Sin proveedores externos obligatorios | SQLite, PDF local, compartición manual |
| CON-005 | Sin correo ni notificaciones automáticas; Telegram mínimo por CR-012 | Sin dependencias nuevas; `FakeTelegram` en CI |
| CON-006 | HTTPS, secretos fuera de logs/código | Sesiones/tokens con hash y headers |
| CON-007 | Retención sin plazo legal ficticio | Baja lógica y proceso manual; no eliminación automática |
| CON-008 | Equipo académico pequeño | Sin Kubernetes, colas ni microservicios |

## 4. Análisis de la SPEC y problemas difíciles

### 4.1 Drivers

| ID | Driver | Origen | Prioridad |
|---|---|---|---|
| DRV-001 | Aislamiento de tenants | RNF-001, BR-001, RF-009, RF-025, AC-028/031/037 | Alta |
| DRV-002 | Snapshot, inmutabilidad y numeración | RF-007/008/015, BR-002/003/008/009/018, AC-004/005/010/039 | Alta |
| DRV-003 | Cálculo determinista y validación | RF-005/006, BR-004/017, AC-001/002/003/038 | Alta |
| DRV-004 | Consistencia e idempotencia | RF-017/021, BR-021, RNF-012, AC-012/043 | Alta |
| DRV-005 | Seguridad de sesión y token público | RF-009/025/026, RNF-007/008, BR-013, AC-020/021/036 | Alta |
| DRV-006 | Viabilidad y simplicidad operativa | CON-001, DEC-017/018/020 | Alta |
| DRV-007 | Testabilidad y medición | RNF-012, AC-032/034/037 | Alta |
| DRV-008 | Auditoría, privacidad y recuperación | RF-023/024/027/029, RNF-005/008/009, AC-018/019/026 | Media |
| DRV-009 | Usabilidad y textos externalizados | RNF-011, AC-035/036 | Media |
| DRV-010 | PDF oficial y determinista | RF-007, RNF-003, BR-003, AC-004/033/039 | Alta |

### 4.2 Problemas difíciles

1. **Reemplazo de versión**: `DEC-015` dice “al emitir”, pero `RF-015`, `BR-008` y `BR-018` dicen “al registrar compartición”. Ver CR-001.
2. **Latencia**: `RNF-002` dice p95 ≤ 1 s; `AC-032` exige ≤ 500 ms y cálculo ≤ 200 ms. Ver CR-002.
3. **Ventana pública**: `RF-025` propone 24 h de lectura posterior; `BR-013` y `DEC-011` permiten hasta 30 días. Ver CR-003.
4. **Clasificación de vista**: `AC-007` aparece en la lista P0 (`AC-001`–`012`) y en P1. Ver CR-004.
5. **Emisión atómica**: el número y el PDF deben nacer juntos; si falla PDF, queda `Borrador` y no se consume número.
6. **Token con URL de un solo uso**: API-033 crea/rota y devuelve la URL; API-029 solo habilita; no hay recuperación desde hash y la caché de idempotencia no contiene secretos.
7. **Redacción de access logs**: filtro de aplicación más redacción en proxy/Uvicorn para `/c/{token}` y `/public/v1/quotes/{token}`.
8. **Concurrencia**: doble clic o solicitudes simultáneas no deben duplicar respuesta, versión, número ni pedido.

## 5. Arquitectura recomendada

```
Navegador interno / Cliente público
        │ HTTPS
        ▼
Frontend SPA (React + TypeScript + Vite)
        │ /api/v1 | /public/v1, cookie sesión + CSRF
        ▼
Backend monolítico modular (Python 3.11 + FastAPI)
┌──────────────────────────────────────────────────────────┐
│ API → Tenant/Auth → Casos de uso → Dominio → Repositorios │
│  │        │             │            │          │         │
│  │        │             │            │          ▼         │
│  │        │             │            │     SQLite WAL      │
│  │        │             │            ▼                    │
│  │        │             │   Calculator / PDF / Tokens     │
│  ▼        ▼             ▼                                 │
│ Auditoría | Rate limit | Reporting simple                │
└──────────────────────────────────────────────────────────┘
```

- Un backend con módulos por dominio; capas `api → application → domain → infrastructure`.
- Frontend separado; sin SSR porque no hay requisito SEO.
- SQLite WAL + Alembic; repositorios permiten migración futura a PostgreSQL.
- Sin colas ni workers: vencimiento con job diario y validación al acceder; PDF síncrono.
- P2 no se implementa ni se deja como dependencia.

## 6. Alternativas evaluadas

| ID | Alternativa | Veredicto |
|---|---|---|
| ALT-001 | Monolito modular + capas | **Seleccionada** |
| ALT-002 | Microservicios por dominio | Rechazada: transacciones distribuidas y sobrecarga operativa |
| ALT-003 | Hexagonal completa global | Rechazada como global; se aplica localmente en cálculo/PDF |
| ALT-004 | Serverless/FaaS | Rechazada: dependencia de proveedor y cold starts |

Matriz (simplicidad 0.25, consistencia 0.25, seguridad 0.20, testabilidad 0.15, evolutividad 0.15):

| Alternativa | Simplicidad | Consistencia | Seguridad | Testabilidad | Evolutividad | Total |
|---|---:|---:|---:|---:|---:|---:|
| ALT-001 | 5 | 5 | 4 | 5 | 4 | **4.65** |
| ALT-002 | 2 | 2 | 4 | 3 | 5 | 3.00 |
| ALT-003 | 3 | 4 | 4 | 5 | 4 | 3.90 |
| ALT-004 | 3 | 2 | 4 | 3 | 4 | 3.10 |

Pesos derivados de la prioridad declarada de drivers: simplicidad/consistencia (Altas, 0.25 cada una), seguridad (Alta + DRV-001/005, 0.20), testabilidad (Media, 0.15) y evolutividad (Media + DRV-008, 0.15). No son medición empírica: en arquitectura temprana se usa juicio técnico trazable a DRVs, no benchmarking. Análisis de sensibilidad: ALT-001 sigue primero con perturbaciones de ±0.05 por peso; supera a ALT-003 en consistencia/simplicidad y a ALT-002 salvo que evolutividad pese >0.5, fuera del contexto P0. Esta decisión cierra el criterio 5 de la revisión arquitectónica; la aprobación final sigue siendo gate humano del paquete.

## 7. Stack tecnológico

| Capa | Decisión | Justificación |
|---|---|---|
| Backend | Python 3.11+, FastAPI, Pydantic v2 | OpenAPI automático y validación declarativa |
| Persistencia | SQLAlchemy 2 + Alembic + SQLite WAL | Cero infra, transacciones y migraciones |
| Cálculo | `Decimal` + centavos enteros + basis points | Cumple BR-004 y AC-001/002/038 |
| PDF | ReportLab, Helvetica, logo PNG/JPG | Pure Python y determinista (RNF-003) |
| Seguridad | Argon2id + sesiones opacas + CSRF + hash de token | RF-025/026, RNF-007/008 |
| Frontend | React 18 + TypeScript + Vite | SPA tipada y simple |
| Formularios | React Hook Form + Zod + textos externalizados | RNF-011, AC-035 |
| Pruebas | pytest + httpx + Playwright opcional | Trazabilidad por AC |
| Despliegue | Uvicorn + nginx/Caddy + backup SQLite | RNF-005, AC-026 |

No se añaden dependencias de Telegram, correo, Redis, Celery, S3 ni Kubernetes: Telegram usa `httpx`, ya incluido en el stack.

## 8. Diagrama C4 — Contexto

`docs/architecture/diagrams/context.mmd`.

```mermaid
C4Context
    title Cotización Express — Contexto
    Person(platform, "Administrador de Plataforma", "Crea tenants y primer Admin")
    Person(admin, "Administrador del Negocio", "Configura tenant y ve todas las cotizaciones")
    Person(seller, "Vendedor", "Crea y gestiona cotizaciones propias")
    Person(client, "Cliente", "Abre enlace y responde")
    System(app, "Cotización Express", "SPA + API + SQLite")
    System_Ext(browser, "Navegador del cliente", "Entrega manual del enlace/PDF")
    Rel(platform, app, "Alta de tenant")
    Rel(admin, app, "Administra")
    Rel(seller, app, "Cotiza")
    Rel(app, browser, "URL pública / PDF")
    Rel(client, browser, "Consulta y responde")
    Rel(browser, app, "Token público")
```

## 9. Diagrama C4 — Contenedores

`docs/architecture/diagrams/containers.mmd`.

```mermaid
C4Container
    title Cotización Express — Contenedores
    Person(user, "Usuario interno / Cliente")
    Container(spa, "Frontend SPA", "React, TypeScript", "UI y formularios")
    Container(api, "API monolítica", "Python, FastAPI", "REST interno y público")
    Container(db, "SQLite WAL", "SQLAlchemy", "Datos, snapshots, PDF BLOB y auditoría")
    Container(calc, "Motor de cálculo", "Decimal", "BR-004 y BR-017")
    Container(pdf, "Generador PDF", "ReportLab", "Documento oficial")
    Rel(user, spa, "Usa")
    Rel(spa, api, "JSON + CSRF")
    Rel(api, db, "SQL")
    Rel(api, calc, "Calcula")
    Rel(api, pdf, "Renderiza")
    Rel(pdf, db, "Guarda BLOB")
```

## 10. Componentes

| ID | Componente | Responsabilidad | Contratos clave |
|---|---|---|---|
| CMP-001 | `api` | Routers, validación, `problem+json` | Todas las API |
| CMP-002 | `identity` | Usuarios, sesiones, roles, reset manual | API-001…005, API-048 |
| CMP-003 | `platform_tenant` | Alta/estado de tenants, configuración, branding, impuestos | API-006/045, API-007/008 |
| CMP-004 | `catalog` | Categorías, productos/servicios | API-016…022 |
| CMP-005 | `customer` | Clientes y baja lógica | API-012…015 |
| CMP-006 | `quoting` | Borradores, líneas, adicionales, versiones, estados, duplicado | API-023…031, API-040 |
| CMP-007 | `calculation` | Motor BR-004/BR-017 | `Calculator` |
| CMP-008 | `pdf` | Vista previa no oficial y documento oficial | API-032, API-046 |
| CMP-009 | `sharing` | Crear/rotar token, activación, revocación | API-028/029/033 |
| CMP-010 | `public_portal` | Consulta, vistas y respuestas | API-041…043 |
| CMP-011 | `order` | Conversión y ciclo del pedido | API-035…038 |
| CMP-012 | `audit_reporting` | Auditoría, timeline, conteos simples | API-031, API-039, API-047 |
| CMP-013 | `infra` | DB, idempotencia, migraciones, settings, logging, rate limit, backup | API-044 |
| CMP-014 | `telegram` | Vinculación, envío y respuestas por bot con `TelegramPort`/`FakeTelegram` | API-049…052 |

## 11. Frontend

Rutas internas: `/login`, `/recuperar`, `/cotizaciones`, `/cotizaciones/nueva`, `/cotizaciones/:id`, `/clientes`, `/catalogo`, `/configuracion`, `/pedidos`. Públicas: `/c/:token`, `/c/:token/pdf`.

Reglas:

- `Emitida` permite ver PDF y copiar el enlace creado por API-033, pero el acceso público no funciona hasta API-029.
- Si el enlace se pierde, API-033 lo rota y avisa que el anterior deja de funcionar; la UI nunca guarda el token.
- `Enviada|Vista` permite responder; `Aceptada` permite convertir si habilitado.
- Textos en catálogo de claves; sin lógica de negocio en etiquetas (AC-035).
- Errores `problem+json` con `title`, `detail`, `field_errors`.
- No se rendering de P2.

## 12. Backend

Capas y reglas:

- API: dependencias de sesión, `TenantContext`, rol y ownership.
- Application: un caso de uso = una transacción.
- Domain: `Money`, `Calculator`, `StateMachine`, `Token`, `Numbering`.
- Infrastructure: repositorios, ReportLab, rate limiter, logger, backup.
- Dominio no importa FastAPI ni SQLAlchemy.
- Todo cambio de estado pasa por `StateMachine` y escribe eventos/auditoría.

Estados: `Borrador`, `Emitida`, `Enviada`, `Vista`, `Aceptada`, `Rechazada`, `AjusteSolicitado`, `Vencida`, `Reemplazada`, `Anulada`, `Convertida`. No existe `PendienteEnvio`.

## 13. Modelo de datos

Detalle en `docs/architecture/DATA_MODEL.md`. Tablas principales: `tenants`, `users`, `sessions`, `password_reset_tokens`, `idempotency_records`, `login_attempts`, `tenant_settings`, `customers`, `categories`, `catalog_items`, `taxes`, `numbering_sequences`, `quote_bases`, `quote_versions`, `quote_snapshots`, `quote_lines`, `quote_additionals`, `quote_documents`, `public_tokens`, `sharing_records`, `view_events`, `responses`, `state_events`, `orders`, `order_events`, `audit_logs`, `public_token_attempts`.

Reglas globales: `tenant_id` obligatorio, FK compuesta, baja lógica, snapshots inmutables, dinero en centavos, porcentajes en bp, auditoría append-only.

## 14. Diagrama ER

`docs/architecture/diagrams/er.mmd`. Incluye relaciones tenant → cotizaciones → versiones → snapshot/líneas/documento/token/respuesta/pedido.

## 15. Contratos de API

Detalle en `docs/architecture/API_CONTRACTS.md`. Convenciones:

- `/api/v1` interno y `/public/v1` público.
- `Idempotency-Key` en emisión, compartición, respuesta, anulación, conversión y versionado; no en API-033 ni API-048.
- `If-Match` en mutaciones de borrador y cambios de estado de pedido.
- Errores `problem+json`; paginación por cursor.
- Auditoría consultable por API-047; alta/estado de tenant por API-006/045; preview por API-046; reset manual por API-048.
- Sin endpoints de exportación CSV ni correo automático; Telegram expone API-049…052 por CR-012.

## 16. Flujos críticos

### A. Tenant y primer Admin
Plataforma crea tenant + Admin; Admin define contraseña; auditoría registra creación.

### B. Constructor y cálculo
Vendedor crea borrador con cliente, líneas, adicionales, descuentos e impuestos; `Calculator` valida y devuelve desglose; se guarda borrador.

### C. Emisión
Validación → transacción inmediata → número base `PREFIJO-AAAA-NNNN` → snapshot → PDF → `Emitida`. Se crea registro de token deshabilitado; la URL se obtiene con API-033. Si falla PDF, rollback y permanece `Borrador`.

### D. Enlace y compartición
API-033 crea/rota token, devuelve URL una sola vez y no usa idempotencia. Desde `Emitida`, usuario copia enlace/descarga PDF y API-029 registra canal/fecha/destinatario, habilita el token y cambia a `Enviada`. Versión anterior pasa a `Reemplazada` solo si es reemplazable (CR-001); `ACEPTADA|CONVERTIDA` conserva su estado. `provider_verified = 0`.

### E. Portal y respuesta
Token válido muestra solo la cotización autorizada. Vista calificable cambia a `Vista` y registra `first_viewed_at`, `last_viewed_at`, `view_count`. Aceptar/rechazar/ajustar guarda timestamp, token referenciado por hash y motivo/comentario.

### F. Ajuste, versión y anulación
`Rechazada|AjusteSolicitado|Vista|Enviada|Vencida` permiten nueva versión. `Emitida(vN)` no reemplaza anterior; `Enviada(vN)` solo la reemplaza si está en estado reemplazable. Anulación requiere motivo, revoca token y es terminal.

### G. Pedido y vencimiento
`Aceptada` + conversión habilitada → `Convertida` + pedido único con snapshot. Job/consulta marcan `Vencida`. Pedido sigue `Pendiente → EnProceso → Completado|Cancelado`.

## 17. Seguridad

Ver `SECURITY_DESIGN.md`. Resumen: Argon2id, sesiones opacas, CSRF, RBAC + ownership, email global único, `tenant_id` obligatorio, token de 256 bits con hash y URL de un solo uso, expiración/revocación/rotación/rate limit, HTTPS, headers, redacción de secretos en aplicación/proxy/Uvicorn, baja lógica y privacidad manual.

## 18. Multi-tenancy

Esquema compartido. `TenantContext` desde sesión; repositorios sin `get(id)` global; FK compuesta; access no revelador (`404`). Plataforma no ve datos comerciales por defecto.

## 19. Consistencia transaccional

| Operación | Garantía |
|---|---|
| Emitir | Número + snapshot + PDF + evento en una transacción |
| Compartir | Token habilitado + sharing record + reemplazo en una transacción |
| Responder | Respuesta + estado + evento; sin duplicados |
| Anular | Motivo + revocación + evento |
| Convertir | Pedido único + snapshot + evento |
| Versionar | Nuevo borrador con `previous_version_id` |

## 20. PDF

Vista previa no oficial y documento oficial inmutable. PDF con datos del snapshot, número, vigencia, logo/color/condiciones. Objetivo ≤10 s; fallo permite reintento sin duplicar número (AC-033). BLOB en DB con SHA-256.

## 21. Concurrencia y rendimiento

- Optimistic locking con `version` e `If-Match`.
- Secuencias `UPDATE ... next_value + 1` en transacción inmediata.
- Objetivo AC-032: p95 ≤500 ms y cálculo ≤200 ms; RNF-002 marca ≤1 s. CR-002.
- Capacidad RNF-004: 10 tenants, 50 usuarios registrados, 20 concurrentes; evidencia en AC-034.
- SQLite WAL con `busy_timeout=5000`.

## 22. Manejo de errores

`problem+json` con `type`, `title`, `status`, `detail`, `instance`, `correlation_id`, `field_errors`. Códigos: 400 negocio, 401 sesión, 403 rol, 404 recurso/token/cross-tenant, 409 transición, 412 versión, 422 esquema, 429 límite, 500 interno.

## 23. Estrategia de pruebas

| Nivel | Alcance | AC |
|---|---|---|
| Unitarias | `Money`, `Calculator`, `StateMachine`, `Token`, `Numbering` | AC-001/002/003/038/043 |
| Integración | API interna y pública, transacciones, RBAC | AC-004…031 |
| Seguridad | Cross-tenant, CSRF, token, rate limit, logs | AC-020/021/028/031/036 |
| PDF | Contenido, número, hash, reintento | AC-004/005/033/039 |
| Medición | Latencia y carga en staging | AC-032/034 |
| Restauración | Backup/restore con dataset documentado | AC-026 |

Las pruebas se nombran `test_acNNN_*` y se enlazan en `ARCHITECTURE_TRACEABILITY.md`. No se afirma que ya pasaron.

## 24. Despliegue

Uvicorn + nginx/Caddy; SQLite en `var/`; backup diario con `sqlite3 .backup`; RPO 24 h y RTO 8 h (RNF-005, AC-026). Variables de entorno para secretos. `GET /health` sin datos sensibles.

## 25. Limitaciones

- Sin correo ni notificaciones configurables; Telegram se limita al mínimo de CR-012.
- Sin exportación CSV ni dashboards.
- Sin supresión/anonimización automatizada.
- Sin certificación legal ni WCAG formal.
- Sin SLA de producción; métricas son objetivos MVP.
- No se ejecutaron pruebas ni mediciones en esta fase.

## 26. Plan de implementación sugerido

1. Fundamentos: FastAPI, Alembic, modelos, `TenantContext`, CI.
2. Dominio: `Money`, `Calculator`, `StateMachine`, repos.
3. Emisión: secuencia, PDF, snapshot, idempotencia.
4. Compartición y portal: token, vistas, respuestas, rate limit.
5. Versionado, anulación, vencimiento y pedido.
6. Frontend y flujos A–G.
7. Hardening: seguridad, backup, medición y documentación.

Entrada para el Planning Agent; no sustituye al plan formal.

## 27. Riesgos

Ver `ARCHITECTURE_RISKS.md`. Principales: CR-001/002/003/004, SQLite bajo concurrencia, fuga de token en aplicación/proxy/Uvicorn, PDF inválido, falta de evidencia de rendimiento. Resueltos en esta revisión: ciclo URL/token, redacción de access logs, nulabilidad de numeración, login global, tablas de idempotencia/login, campos faltantes, endpoints de auditoría/tenant/preview/reset y trazabilidad de IDs.

## 28. Trazabilidad resumida

| Bloque SPEC | Componentes | Contratos | Pruebas |
|---|---|---|---|
| RF-001/002/026, RNF-001, BR-001, AC-021/027/028/031/037 | CMP-001/002/003/013 | Auth/tenant | Seguridad + integración |
| RF-003/004/024, BR-014/022, AC-019/029/030 | CMP-004/005 | Catálogo/clientes | Integración |
| RF-005/006, BR-004/017, AC-001/002/003/038 | CMP-006/007 | Constructor | Unitarias |
| RF-007/008/015, BR-002/003/008/009/018, AC-004/005/010/039 | CMP-006/008 | Emisión/versión | PDF + integración |
| RF-009/011/012/013/014/025/031, BR-005/011/012/013, AC-006/007/008/009/020 | CMP-009/010 | Portal/compartir | Seguridad + integración |
| RF-016/017/018/021, BR-006/007/016/019, AC-011/012/013/016/046 | CMP-006/011 | Vigencia/pedido | Integración |
| RF-019/022/023/027/029, RNF-005/008/009/012, AC-014/017/018/026/032/034/036/043 | CMP-012/013 | Consulta/auditoría | Medición + auditoría |

Matriz completa: `docs/architecture/ARCHITECTURE_TRACEABILITY.md`.

## 29. Change Requests detectadas

| ID | Conflicto | Regla provisional | Recomendación |
|---|---|---|---|
| CR-001 | `DEC-015` dice reemplazo al emitir; `RF-015`, `BR-008`, `BR-018` y flujo 8.2 dicen al registrar compartición | Reemplazar al pasar a `Enviada` | Confirmar y ajustar `DEC-015` |
| CR-002 | `RNF-002` ≤1 s vs `AC-032` ≤500 ms y cálculo ≤200 ms | Diseñar para AC-032 | Alinear RNF-002 con AC-032 |
| CR-003 | `RF-025` propone 24 h de lectura vs `BR-013`/`DEC-011` 30 días | 30 días lectura; acciones hasta `valid_until` | Confirmar BR-013 |
| CR-004 | `AC-007` aparece en P0 (`AC-001`–`012`) y en P1 | Implementar vista básica por bajo costo, sin bloquear P0 | Confirmar clasificación |
| CR-012 | `PLAN-001 v0.4` eleva Telegram a P0 mientras `SPEC-001`/`ARCH-001 v1.0` lo clasifican P2 | Aplicar Telegram mínimo sin modificar la SPEC; bot único de plataforma y `FakeTelegram` en pruebas | Confirmación formal de Producto pendiente |

No se modificó `docs/spec.md`.

## 30. Autoevaluación de defensa

- **¿Por qué monolito?**: consistencia local y despliegue simple en 10 días; permite extraer módulos después.
- **¿Por qué SQLite?**: suficiente para RNF-004, cero infra y backup simple; SQLAlchemy permite migrar.
- **¿Por qué PDF en BLOB?**: atomicidad con número y snapshot; restore simple.
- **¿Cómo se evita cross-tenant?**: `tenant_id` obligatorio, repos sin acceso global y pruebas.
- **¿Qué no se promete?**: P2 (salvo Telegram mínimo por CR-012), correo, export CSV, certificación legal ni rendimiento medido.

---
document_id: SECURITY-DESIGN-001
titulo: Diseño de seguridad de Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
architecture_ref: ARCH-001
version: 1.0
estado: PROPOSED
---

# Diseño de seguridad — Cotización Express

## 1. Alcance

Este documento cubre autenticación, autorización, aislamiento multitenant, protección del enlace público, manejo de secretos, auditoría, privacidad técnica y controles de transporte. No declara cumplimiento legal pleno; la ratificación de Ley 1581 continúa pendiente según la SPEC.

## 2. Principios

1. **Nunca confiar en el cliente**: tenant, rol y permisos se derivan de la sesión en servidor.
2. **Secretos nunca en claro en reposo**: contraseñas, sesiones, CSRF y tokens públicos se almacenan con hash.
3. **Denegar por defecto**: un endpoint sin decorador de permiso falla en pruebas de seguridad.
4. **Errores neutrales**: resource inexistente, token inválido y cross-tenant devuelven mensajes indistinguibles.
5. **Auditar toda acción sensible**: emisión, compartición, respuesta, conversión, cambios de configuración y accesos cross-tenant.
6. **Simplicidad auditable**: sin JWT en navegador, sin OAuth, sin secretos en el frontend.

## 3. Modelo de amenazas (STRIDE resumido)

| Amenaza | Vector | Activo afectado | Control |
|---|---|---|---|
| Spoofing | Robo de sesión | Cuenta interna | Cookie HttpOnly + Secure + SameSite, hash en DB, logout revoca |
| Spoofing | Reutilización de token público | Cotización | Token opaco 256 bit, hash único, expiración y revocación |
| Tampering | Edición de cotización emitida | Integridad | Snapshot inmutable + `If-Match` + estado |
| Tampering | CSRF | Acciones internas | Token CSRF sincronizado en header |
| Repudiation | Cambio de estado sin rastro | Auditoría | `audit_logs` + `state_events` append-only |
| Information disclosure | Cross-tenant | Datos de empresa | `tenant_id` obligatorio y repositorios con filtro |
| Information disclosure | Token en referrer/logs | Enlace público | `Referrer-Policy: no-referrer`, filtro de logs, hash |
| DoS | Fuerza bruta login | Cuenta | Rate limit por IP+email y backoff |
| DoS | Abuso del portal público | API pública | Rate limit por hash+IP bucket |
| Elevation | Vendedor ve otras cotizaciones | Confidencialidad | RBAC + ownership check en servicio |

## 4. Autenticación interna

### 4.1 Flujo de login

1. Cliente envía `email` y `password` a `POST /api/v1/auth/login`.
2. Backend normaliza email y busca usuario activo por `UNIQUE(email)` global.
3. Verifica Argon2id con parámetros:
   - `time_cost=2`, `memory_cost=65536 KiB`, `parallelism=2`, `hash_len=32`, `salt_len=16` (ajustables por entorno).
4. Si falla, incrementa `login_attempts.email_hash + ip_bucket` y devuelve `401` genérico.
5. Si éxito:
   - Genera `session_token = secrets.token_urlsafe(32)`.
   - Almacena `sha256(session_token)` en `sessions.token_hash`.
   - Genera `csrf_token = secrets.token_urlsafe(32)` y guarda su hash.
   - Fija cookies:
     - `session=<token>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=28800`
     - `csrf=<token>; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=28800`
   - Devuelve `csrf_token` en el body para que el SPA lo reenvíe en `X-CSRF-Token`.
6. `correlation_id` se incluye en la respuesta y en logs.

### 4.2 Sesiones

| Propiedad | Valor |
|---|---|
| TTL | 8 h |
| Renovación | No automática en P0; expira y requiere login |
| Revocación | `POST /logout`, cambio de contraseña, inactivación por Admin, desactivación de tenant |
| Almacenamiento | Hash SHA-256 en SQLite |
| Rotación | Solo en reset de contraseña (revoca todas las sesiones) |

### 4.3 Recuperación de contraseña

- Token: 32 bytes aleatorios, base64url. API-048 lo devuelve una sola vez al `BUSINESS_ADMIN`; la entrega al usuario es manual y queda fuera del sistema.
- `POST /auth/password/forgot` siempre devuelve `202`, no crea token ni envía correo; evita revelar existencia de cuenta.
- Hash SHA-256 en `password_reset_tokens` con `issued_by`.
- Expira en 30 min, un solo uso; al usarse revoca todas las sesiones.
- Contraseña mínima: 10 caracteres, al menos una letra y un número. Sin complejidad excesiva.

## 5. Autorización

### 5.1 Matriz RBAC

| Acción | PLATFORM_ADMIN | BUSINESS_ADMIN | SELLER |
|---|---|---|---|
| Crear tenant | Sí | No | No |
| Activar/desactivar tenant | Sí | No | No |
| Configurar tenant | No | Sí | No |
| Crear usuarios del tenant | No | Sí | No |
| Emitir token de reset de usuario | No | Sí | No |
| Crear/editar cliente | No | Sí | Sí |
| Crear/editar catálogo | No | Sí | No |
| Crear cotización | No | Sí | Sí |
| Editar cotización propia en borrador | No | Sí | Sí |
| Ver cotizaciones del tenant | No | Todas | Solo propias |
| Emitir/compartir/rotar link | No | Todas | Solo propias |
| Vista previa no oficial | No | Todas | Solo propias |
| Consultar auditoría | No | Sí | No |
| Convertir a pedido | No | Sí | Solo propias |
| Cambiar estado de pedido | No | Sí | Solo propios |
| Reportes/export simple | No | Sí | Solo agregados propios |
| Portal público con token | N/A | N/A | N/A |

### 5.2 Aislamiento

- `TenantContext` se inyecta desde sesión; ningún endpoint acepta `tenant_id` del cliente.
- Repositorios exponen `list(tenant_id, filters)` y `get(tenant_id, id)`. No existe `get(id)`.
- Consultas con FK compuesta `tenant_id` evitan referencias cruzadas.
- Prueba obligatoria `test_cross_tenant_cannot_read_quote`.
- Admin de Plataforma no consulta datos de negocio en P0; solo alta (API-006) y activación/desactivación (API-045) de tenants.

## 6. Protección del enlace público

### 6.1 Generación

- `token = base64url(secrets.token_bytes(32))` (256 bits de entropía).
- API-033 crea/rota el token, lo devuelve una vez en `public_url` y persiste solo `token_hash`, `token_prefix = token[:4]`, `tenant_id`, `quote_version_id`, expiraciones y estado `DISABLED`.
- API-029 solo habilita el token vigente; jamás devuelve URL, token ni su prefijo en respuestas idempotentes.
- No existe endpoint para recuperar el token desde `token_hash`; si se pierde, se rota con auditoría.
- Nunca se guarda en `localStorage`, logs, correos automáticos ni analítica.

### 6.2 Expiración y revocación

| Momento | Comportamiento |
|---|---|
| `now <= valid_until` | Lectura y respuesta permitidas |
| `valid_until < now <= valid_until + 30 días` | Solo lectura (BR-013, CR-003) |
| `now > expires_at_read` | `404` neutral |
| `revoked_at != NULL` | `404` inmediato |
| API-033 rota enlace vigente | Revocar token anterior y mantener estado comercial |
| Cotización `ANULADA` o `REEMPLAZADA` | Revocar tokens asociados en la misma transacción |

### 6.3 Rate limiting

| Endpoint | Límite | Clave |
|---|---|---|
| `GET /public/v1/quotes/{token}` | 20 / min | `token_prefix + ip_bucket` |
| `POST /public/v1/quotes/{token}/response` | 5 / 10 min | `token_prefix + ip_bucket` |
| `POST /auth/login` | 5 / 15 min | `sha256(email) + ip_bucket` |
| `POST /auth/password/forgot` | 3 / hora | `sha256(email)` |

`ip_bucket` es `/24` para IPv4 o primeros 48 bits para IPv6, o hash truncado; nunca IP completa en DB. Login y forgot usan `login_attempts`; rutas públicas usan `public_token_attempts`. Respuesta `429` con `Retry-After`.

### 6.4 Portal público

- `Referrer-Policy: no-referrer`.
- El PDF se sirve con `Content-Disposition: inline` y `Cache-Control: private, max-age=300`.
- HTML del portal no incluye el token en títulos ni metadatos.
- Los formularios de respuesta requieren `Idempotency-Key` para evitar doble aceptación.

### 6.5 Redacción en logs de transporte

El filtro de aplicación no basta. La configuración de despliegue debe redactar la ruta completa en **proxy y Uvicorn access log**:

```text
nginx: log_format redacted '... "$request_uri" ...'; map $request_uri $redacted_uri { ~^/c/[^?\s]+ /c/[REDACTED]; ~^/public/v1/quotes/[^?\s]+ /public/v1/quotes/[REDACTED]; default $request_uri; }
Uvicorn: --log-config logging.yaml  # formatter con regex /c/[^?\s]+ y /public/v1/quotes/[^?\s]+ -> [REDACTED]
```

Debe existir prueba de regresión que consulte `/c/<token>` y `/public/v1/quotes/<token>/pdf` y confirme que ni el access log del proxy ni el de Uvicorn contienen el token.

## 7. Protección de datos y privacidad técnica

| Dato | Clasificación | Tratamiento |
|---|---|---|
| Contraseña | Secreto | Argon2id; nunca logs |
| Sesión/CSRF | Secreto | Hash en DB; cookie HttpOnly |
| Token público | Secreto portador | Hash en DB; no en logs; URL solo en API-033 |
| URL de reset | Secreto portador | Hash en DB; entregada manualmente; no en caché |
| Respuesta idempotente | Datos + posibles secretos | `response_json` filtrado; sin URLs de token/reset |
| NIT/razón social | Confidencial tenant | Filtro por tenant |
| Correo/contacto cliente | Personal | Solo backend interno; no portal público |
| Dirección IP | Personal | No se persiste; solo bucket efímero para rate limit |
| User-Agent | Personal/forense | No se persiste; solo flag `BOT_UA` |
| PDF | Confidencial | BLOB con hash; acceso autorizado |

Cumplimiento técnico previsto:

- Borrado lógico de clientes/catálogo y conservación de snapshots (BR-014, RF-024); sin plazo legal ficticio (BR-015).
- Solicitudes de supresión/anonimización se tramitan manualmente (RF-027); automatización es P2 (AC-045).
- Auditoría append-only y sin secretos (RNF-008, BR-020); acceso restringido.
- Backup cifrado en reposo externo es responsabilidad operativa (RF-029, RNF-005); no se declara certificación.
- Entrega manual de enlace/PDF sin proveedor externo (RNF-010); no se atribuye entrega ni lectura cierta.

## 8. Headers y transporte

```text
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Referrer-Policy: no-referrer
Permissions-Policy: geolocation=(), microphone=(), camera=()
Cache-Control: no-store  # endpoints internos
```

- HTTPS obligatorio fuera de localhost.
- En desarrollo local se permite HTTP solo en `127.0.0.1`.
- El proxy invierte TLS; la app confía en `X-Forwarded-Proto` solo si viene del proxy configurado.

## 9. Auditoría y logging

Eventos obligatorios:

| Evento | Datos auditados |
|---|---|
| `LOGIN_SUCCESS` / `LOGIN_FAILED` | `user_id` o email hash, correlation id |
| `QUOTE_ISSUED` | `quote_version_id`, `quote_number`, totals |
| `TOKEN_CREATED` / `TOKEN_ROTATED` | `quote_version_id`, `token_prefix`, motivo |
| `QUOTE_SHARED` | `quote_version_id`, channel, `token_prefix`, `replacement_skipped_reason` |
| `PUBLIC_QUOTE_VIEWED` | `quote_version_id`, `qualified` |
| `PUBLIC_RESPONSE_RECEIVED` | `quote_version_id`, type |
| `QUOTE_CONVERTED` | `quote_version_id`, `order_id` |
| `TENANT_SETTINGS_UPDATED` | campos cambiados, sin logo binario |
| `TENANT_STATE_CHANGED` | `tenant_id`, estado anterior/nuevo, motivo |
| `PASSWORD_RESET_TOKEN_ISSUED` | `user_id`, `issued_by`, expiración; sin token/URL |
| `AUDIT_QUERY` | filtros, actor, correlation id |
| `CROSS_TENANT_DENIED` | actor, entity, correlation id |
| `TOKEN_REVOKED` | `quote_version_id`, motivo |

Reglas:

- Logs JSON a stdout con `level`, `timestamp`, `correlation_id`, `event`, `actor_id`, `tenant_id`.
- Filtro que reemplaza por `[REDACTED]` cualquier clave: `password`, `token`, `token_url`, `authorization`, `cookie`, `csrf`, `secret`, `api_key`.
- Nunca se loguea el body completo de `/public/*` ni `/auth/*`.
- Access logs de proxy y Uvicorn aplican la redacción de la sección 6.5.
- Respuestas cacheadas por idempotencia se filtran con la misma lista antes de persistirse.

## 10. Manejo de secretos y configuración

- Variables de entorno: `SECRET_KEY`, `CSRF_SECRET`, `ARGON2_MEMORY_COST`, `DB_PATH`, `PUBLIC_BASE_URL`, `LOG_LEVEL`.
- `.env` solo en local y excluido por `.gitignore`.
- En despliegue, secretos inyectados por el entorno del contenedor/VM.
- Rotación de `SECRET_KEY`: invalida sesiones; procedimiento documentado.
- No se usan claves de API externas en P0.

## 11. Pruebas de seguridad obligatorias

| Prueba | Expectativa |
|---|---|
| Login con contraseña errónea 6 veces | 429 y cuenta no bloqueada permanentemente |
| Sesión sin CSRF en PATCH | 403 |
| Vendedor consulta cotización de otro tenant | 404 |
| Vendedor consulta cotización de su tenant pero de otro vendedor | 404 |
| Token modificado | 404 neutral |
| Token expirado para acción, vigente para lectura | lectura 200, respuesta 409 |
| Token revocado tras anulación | 404 |
| Reintento de compartir con misma Idempotency-Key | mismo `token_prefix`, sin URL ni segundo token |
| API-033 devuelve URL; API-029 y caché no | pase |
| `/c/<token>` en access logs de proxy y Uvicorn | `[REDACTED]` |
| Token perdido: API-033 rota y antiguo 404 | pase |
| Intento de doble conversión a pedido | 201 primera, 409 segunda |
| Log de login no contiene password | pase |

## 12. Incidentes y respuesta

1. Sospecha de fuga de token: revocar todos los `public_tokens` del tenant afectado desde procedimiento operativo auditado.
2. Sospecha de sesión comprometida: `DELETE sessions WHERE user_id = ?` y forzar reset.
3. Acceso cross-tenant detectado: preservar logs, bloquear actor y revisar `audit_logs`.
4. Error de PDF con possible correlación: no reintentar ciegamente; usar `Idempotency-Key` y revisar transacción.

## 13. Decisiones tomadas

| ID | Decisión | Alternativa descartada | Justificación |
|---|---|---|---|
| SEC-001 | Sesiones opacas en DB | JWT en localStorage | Revocación inmediata y menor riesgo XSS |
| SEC-002 | Argon2id | SHA-256 simple / bcrypt | Resistencia a GPU y parámetros ajustables |
| SEC-003 | Token público hash | Token en claro en DB | Contención ante fuga de backup |
| SEC-004 | Rate limit en DB/local | Proveedor externo | Sin infra adicional en MVP |
| SEC-005 | RBAC en backend | Solo ocultar botones | El cliente no es confiable |
| SEC-006 | URL de token solo en API-033 | URL en compartir/idempotencia/caché | Evita recuperación y secrecia en claro |
| SEC-007 | Redacción en proxy y Uvicorn | Solo filtro de aplicación | Access logs también filtran secretos |
| SEC-008 | Email global único | Email por tenant | Login sin pedir tenant y sin ambigüedad |

## 14. Verificación final

La seguridad de la arquitectura se considera lista para Planning cuando:

- Todos los endpoints internos tienen dependencia de sesión + tenant + permiso.
- El portal público no expone datos internos ni token en respuestas de error.
- Las pruebas de la sección 11 estén incluidas en `docs/plan.md`.
- La CR-003 (ventana de lectura) esté confirmada por Product Owner.

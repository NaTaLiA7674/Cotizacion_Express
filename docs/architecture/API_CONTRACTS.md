---
document_id: API-CONTRACTS-001
titulo: Contratos de API de Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
architecture_ref: ARCH-001
version: 1.1
estado: PROPOSED
---

# Contratos de API — Cotización Express

## 0. Changelog v1.1

- CR-012: API-049…052 definen vinculación, desvinculación, envío y webhook de Telegram mínimo.
- Cross-tenant se responde con `404` para no revelar existencia de recursos ajenos.
- Rate limit público por bucket de IP: 30/min para lecturas API-041/042 y 10/min para respuestas API-043; API-029 mantiene 10/min por tenant.
- Se documentan `features.telegram_enabled`, `global_discount_bp` y `replacement_skipped_reason`.

## 1. Principios

- REST sobre HTTPS, JSON UTF-8.
- Base interna: `/api/v1`. Base pública: `/public/v1`.
- OpenAPI 3.1 se genera desde FastAPI y se publica en `/openapi.json`; `docs/api/openapi.yaml` se generará en TASK-001 del plan.
- Errores usan `application/problem+json` (RFC 9457).
- Ningún contrato expone `token`, `token_hash`, `password_hash`, `session_id` ni datos de otro tenant.
- Operaciones con efectos laterales son idempotentes mediante `Idempotency-Key`.
- Mutaciones de entidades con `version` usan `If-Match`.
- Los montos se serializan como **string decimal** con 2 decimales: `"192.78"`. Nunca como número JSON.
- Los porcentajes se serializan como string: `"15.00"`; internamente se guardan en basis points.

## 2. Convenciones de request

```http
Authorization: (no se usa; sesión en cookie HttpOnly)
Cookie: session=<opaque>; csrf=<csrf-token>
X-CSRF-Token: <csrf-token>
Content-Type: application/json
Idempotency-Key: <uuid-v4>   # solo mutaciones críticas
If-Match: "3"                # cuando el recurso expone version
X-Correlation-Id: <uuid-v4>  # opcional; si falta, backend genera uno
```

Reglas:

- `Idempotency-Key` se guarda con hash por `(actor_id, endpoint, key)` y respuesta cacheada 24 h.
- `If-Match` debe coincidir con `version` actual; si no, `412 Precondition Failed`.
- `limit` máximo 100; `cursor` opaco codifica `created_at + id`.

## 3. Formato de error

```json
{
  "type": "https://errors.cotizacion.local/state-conflict",
  "title": "Conflicto de estado",
  "status": 409,
  "detail": "La cotización ya fue emitida; use /new-version.",
  "instance": "/api/v1/quotes/9e1f.../issue",
  "correlation_id": "01J9...",
  "field_errors": [
    {"field": "valid_until", "message": "Debe ser mayor a la fecha actual."}
  ]
}
```

| Código | Uso Principal |
|---|---|
| 400 | Parámetro de negocio inválido |
| 401 | Sesión ausente/expirada |
| 403 | Rol insuficiente |
| 404 | Recurso inexistente, token inválido o cross-tenant |
| 409 | Transición inválida / duplicado lógico |
| 412 | `If-Match` no coincide |
| 422 | Error de esquema Pydantic |
| 429 | Rate limit |
| 500 | Error interno con `correlation_id` |

## 4. Catálogo de endpoints

| ID | Método | Ruta | Actor | Propósito | Idempotencia |
|---|---|---|---|---|---|
| API-001 | POST | `/api/v1/auth/login` | Público | Iniciar sesión | No |
| API-002 | POST | `/api/v1/auth/logout` | Autenticado | Revocar sesión | Sí |
| API-003 | POST | `/api/v1/auth/password/forgot` | Público | Solicitar recuperación | No (rate limit) |
| API-004 | POST | `/api/v1/auth/password/reset` | Público | Definir contraseña | Sí |
| API-005 | GET | `/api/v1/auth/session` | Autenticado | Obtener perfil y CSRF | No |
| API-006 | POST | `/api/v1/platform/tenants` | `PLATFORM_ADMIN` | Alta de tenant + primer Admin | Sí |
| API-045 | PATCH | `/api/v1/platform/tenants/{id}/state` | `PLATFORM_ADMIN` | Activar/desactivar tenant (CL-016) | Sí |
| API-007 | GET | `/api/v1/tenant/settings` | Admin | Leer configuración | No |
| API-008 | PATCH | `/api/v1/tenant/settings` | Admin | Actualizar branding/vigencia | Sí |
| API-009 | GET | `/api/v1/users` | Admin | Listar usuarios | No |
| API-010 | POST | `/api/v1/users` | Admin | Crear Vendedor/Admin | Sí |
| API-011 | PATCH | `/api/v1/users/{id}` | Admin | Activar/inactivar/cambiar rol | Sí |
| API-048 | POST | `/api/v1/users/{id}/password-reset-token` | Admin | Emitir enlace de recuperación de un solo uso | No |
| API-012 | GET | `/api/v1/customers` | Interno | Listar clientes | No |
| API-013 | POST | `/api/v1/customers` | Interno | Crear cliente | Sí |
| API-014 | GET | `/api/v1/customers/{id}` | Interno | Detalle cliente | No |
| API-015 | PATCH | `/api/v1/customers/{id}` | Interno | Editar cliente | Sí |
| API-016 | GET | `/api/v1/categories` | Interno | Listar categorías | No |
| API-017 | POST | `/api/v1/categories` | Admin | Crear categoría | Sí |
| API-018 | GET | `/api/v1/catalog-items` | Interno | Listar ítems | No |
| API-019 | POST | `/api/v1/catalog-items` | Admin | Crear ítem | Sí |
| API-020 | PATCH | `/api/v1/catalog-items/{id}` | Admin | Editar ítem | Sí |
| API-021 | GET | `/api/v1/taxes` | Interno | Listar impuestos | No |
| API-022 | POST | `/api/v1/taxes` | Admin | Crear impuesto | Sí |
| API-023 | GET | `/api/v1/quotes` | Interno | Listar/buscar cotizaciones | No |
| API-024 | POST | `/api/v1/quotes` | Vendedor/Admin | Crear borrador | Sí |
| API-025 | GET | `/api/v1/quotes/{id}` | Interno | Detalle de cotización | No |
| API-026 | PATCH | `/api/v1/quotes/{id}` | Dueño/Admin | Editar borrador | Sí (`If-Match`) |
| API-027 | POST | `/api/v1/quotes/{id}/cancel` | Dueño/Admin | Anular con motivo y revocar token | Sí |
| API-028 | POST | `/api/v1/quotes/{id}/issue` | Dueño/Admin | Emitir + PDF + número + registro de token deshabilitado | Sí |
| API-029 | POST | `/api/v1/quotes/{id}/share` | Dueño/Admin | Habilitar token y registrar compartición | Sí |
| API-030 | POST | `/api/v1/quotes/{id}/new-version` | Dueño/Admin | Crear nueva versión desde snapshot | Sí |
| API-031 | GET | `/api/v1/quotes/{id}/history` | Interno | Historial de versiones/estados | No |
| API-032 | GET | `/api/v1/quotes/{id}/pdf` | Interno | Descargar PDF oficial | No |
| API-033 | POST | `/api/v1/quotes/{id}/public-link` | Dueño/Admin | Crear/rotar token deshabilitado y devolver URL una vez | No |
| API-034 | POST | `/api/v1/quotes/{id}/responses` | Dueño/Admin | Registrar respuesta manual | Sí |
| API-035 | POST | `/api/v1/quotes/{id}/convert-to-order` | Dueño/Admin | Convertir a pedido | Sí |
| API-036 | GET | `/api/v1/orders` | Interno | Listar pedidos | No |
| API-037 | GET | `/api/v1/orders/{id}` | Interno | Detalle pedido | No |
| API-038 | PATCH | `/api/v1/orders/{id}` | Admin/Vendedor dueño | Cambiar estado pedido | Sí (`If-Match`) |
| API-039 | GET | `/api/v1/reports/quote-metrics` | Interno | Indicadores simples P1 | No |
| API-040 | POST | `/api/v1/quotes/{id}/duplicate` | Dueño/Admin | Duplicar cotización a borrador | Sí |
| API-041 | GET | `/public/v1/quotes/{token}` | Público | Consulta pública | No |
| API-042 | GET | `/public/v1/quotes/{token}/pdf` | Público | Descargar PDF público | No |
| API-043 | POST | `/public/v1/quotes/{token}/response` | Público | Aceptar/rechazar/ajustar | Sí |
| API-046 | POST | `/api/v1/quotes/{id}/preview` | Dueño/Admin | Vista previa no oficial (sin número ni BLOB) | No |
| API-047 | GET | `/api/v1/audit-events` | Admin | Consultar auditoría del tenant | No |
| API-049 | POST | `/api/v1/customers/{customer_id}/telegram/link` | Interno | Generar deep link de vinculación de un solo uso | No |
| API-050 | DELETE | `/api/v1/customers/{customer_id}/telegram` | Interno | Desvincular cliente del bot | Sí |
| API-051 | POST | `/api/v1/quotes/{id}/share/telegram` | Dueño/Admin | Enviar PDF y botones por Telegram | Sí (`If-Match`) |
| API-052 | POST | `/telegram/webhook` | Bot de plataforma | Recibir actualizaciones y callbacks cuando `TELEGRAM_MODE=webhook` | No |
| API-044 | GET | `/health` | Infra | Healthcheck sin datos sensibles | No |

Nota: no existen endpoints para correo automático, notificaciones configurables ni exportación CSV (`RF-028`, `RF-030`, `RF-032`). Telegram mínimo se incluye por CR-012 con API-049…052 y `features.telegram_enabled` en API-005; el token del bot nunca se expone al frontend ni se guarda en el tenant. API-039 entrega solo conteos simples. El token público se obtiene con API-033, nunca se reconstruye desde hash ni se guarda en respuestas de idempotencia.

## 5. Esquemas comunes

### `Money`

```json
{
  "amount": "192.78",
  "currency": "COP"
}
```

### `Totals`

```json
{
  "subtotal": {"amount": "200.00", "currency": "COP"},
  "line_discounts": {"amount": "10.00", "currency": "COP"},
  "global_discount": {"amount": "5.00", "currency": "COP"},
  "taxable_base": {"amount": "185.00", "currency": "COP"},
  "taxes": {"amount": "35.15", "currency": "COP"},
  "total": {"amount": "220.15", "currency": "COP"}
}
```

### `QuoteVersionView`

```json
{
  "id": "9e1f...",
  "base_id": "3bd0...",
  "version_number": 1,
  "status": "ENVIADA",
  "quote_number": "COT-2026-0001",
  "customer_id": "a21c...",
  "seller_id": "551a...",
  "issue_date": "2026-11-24",
  "share_date": "2026-11-24T15:30:00Z",
  "created_at": "2026-11-24T14:00:00Z",
  "updated_at": "2026-11-24T15:30:00Z",
  "valid_until": "2026-12-09T23:59:59-05:00",
  "conditions": "Pago contra entrega.",
  "notes": "Cliente solicita demostración.",
  "lines": [
    {
      "id": "4cd0...",
      "catalog_item_id": "9ab2...",
      "description": "Servicio profesional",
      "unit": "unidad",
      "quantity": 1,
      "unit_price": {"amount": "220.15", "currency": "COP"},
      "discount": {"amount": "0.00", "currency": "COP"},
      "line_total": {"amount": "220.15", "currency": "COP"},
      "tax_rate": "0.00"
    }
  ],
  "totals": {"total": {"amount": "220.15", "currency": "COP"}},
  "version": 2,
  "has_pdf": true,
  "public_token_state": "ENABLED"
}
```

### `Page<T>`

```json
{
  "items": [],
  "next_cursor": "eyJjcmVhdGVkX2F0Ijoi...",
  "has_more": false
}
```

## 6. Contratos de autenticación y tenant

### API-001 — Login

Request:

```json
{"email": "vendedor@empresa.com", "password": "..."}
```

Response `200`:

```json
{"user_id": "551a...", "role": "SELLER", "tenant_id": "b7a1...", "csrf_token": "..."}
```

Efectos: crea `sessions`, fija cookies `session` y `csrf`. El email interno es **único globalmente** (incluye `PLATFORM_ADMIN`), por lo que no se solicite tenant en login. Errores: `401` credenciales inválidas, `429` demasiados intentos según `login_attempts`.

### API-003/004/048 — Recuperación

`POST /password/forgot` con `{"email": "..."}` responde siempre `202` y **no crea token ni envía correo**; la UI indica al usuario que contacte al Admin. `POST /users/{id}/password-reset-token` (API-048, Admin) crea un token de un solo uso, devuelve la URL una sola vez y la entrega se hace manualmente fuera del sistema. `POST /password/reset` con `{"token": "...", "new_password": "..."}` responde `204`. Token válido 30 min; al usarse revoca todas las sesiones.

### API-006 — Alta de tenant

Request:

```json
{
  "razon_social": "Empresa S.A.S.",
  "nit": "900123456-7",
  "email_contacto": "admin@empresa.com",
  "admin": {"full_name": "Ana Pérez", "email": "admin@empresa.com"}
}
```

Response `201`: `{"tenant_id": "...", "admin_user_id": "..."}`. No devuelve secretos en una respuesta idempotente.

Solo `PLATFORM_ADMIN`. Crea tenant, settings y usuario en una transacción; el enlace de activación se genera por separado con API-048.

### API-045 — Activar/desactivar tenant

Request: `{"active": false, "reason": "Suspensión administrativa"}`. Solo `PLATFORM_ADMIN`. `activo = 0` bloquea inmediatamente nuevos logins y acciones comerciales del tenant; no borra ni oculta históricos. Sesiones activas se revocan en la misma transacción y se audita `TENANT_STATE_CHANGED` (CL-016).

### API-008 — Configuración

Campos editables: `razon_social`, `identificacion`, `email_contacto`, `telefono_contacto`, `direccion`, `contacto_nombre`, `logo` (base64 PNG/JPG ≤2 MB), `primary_color`, `days_valid` (1–90), `quote_prefix`, `order_prefix`, `conditions`, `conversion_enabled`. Dirección y contactos son obligatorios para el PDF. Rechaza `currency` distinto de `COP` con `400`.

## 7. Contratos de cotización

### API-024 — Crear borrador

Request:

```json
{
  "customer": {"id": "a21c..."},
  "seller_id": "551a...",
  "lines": [
    {
      "catalog_item_id": "c10a...",
      "description": "Servicio de instalación",
      "unit": "hora",
      "quantity": 2,
      "unit_price": {"amount": "100.00", "currency": "COP"},
      "line_discount": {"type": "PERCENT", "value": "5.00"},
      "tax_rate": "19.00"
    }
  ],
  "additional_charges": [],
  "global_discount": {"type": "PERCENT", "value": "3.00"},
  "conditions": "Pago contra entrega.",
  "notes": "Cliente solicita demostración."
}
```

Response `201`: `QuoteVersionView` en `BORRADOR` con `version: 1`.

Reglas: `quantity > 0`, precios ≥ 0, descuento ≤ 100 % si `PERCENT`, impuestos ≥ 0. Cliente e ítems deben pertenecer al tenant.

### API-026 — Editar borrador

Mismo cuerpo parcial que API-024. Requiere `If-Match`. Solo permitido mientras `status = BORRADOR`. Actualiza los campos mutables del borrador (incluye descuento global, condiciones y observaciones) y recalcula totales; `quote_snapshots` solo se crea al emitir y nunca se reemplaza. `409` si ya emitida; `412` si versión desactualizada.

### API-027 — Anular

Request: `{"reason": "Solicitud del cliente"}`. Requiere `Idempotency-Key`. Solo desde `BORRADOR|EMITIDA|ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO`. Efectos: estado `ANULADA`, revocación de tokens, evento y auditoría. `409` si está `CONVERTIDA`, `REEMPLAZADA` o ya `ANULADA`.

### API-028 — Emitir

Request: `{}` (o `{"valid_until": "2026-12-20T23:59:59-05:00"}` opcional; por defecto fecha de emisión + días configurados a las 23:59:59 de `America/Bogota`). Se acepta cualquier offset, se normaliza a UTC y se interpreta en `America/Bogota`. Requiere `Idempotency-Key` y `If-Match`.

Efectos atómicos: secuencia `COT-YYYY-NNNN`, snapshot con número, PDF BLOB, estado `EMITIDA`, eventos y un registro `public_tokens` deshabilitado sin devolver su valor. Respuesta `200` con `QuoteVersionView`. La URL observable se obtiene con API-033. Errores: `409` si no es borrador; `500` con correlation id si falla PDF (permanece `BORRADOR` y no consume número).

### API-029 — Compartir

Request:

```json
{
  "channel": "MANUAL",
  "recipient": "3001234567",
  "note": "Enlace copiado y entregado al cliente"
}
```

Response `200`:

```json
{
  "quote_version_id": "9e1f...",
  "status": "ENVIADA",
  "public_token_state": "ENABLED",
  "token_prefix": "c1J3",
  "expires_at_read": "2027-01-08T23:59:59-05:00",
  "expires_at_action": "2026-12-09T23:59:59-05:00",
  "replaced_version_id": "older-version-id",
  "replacement_skipped_reason": null,
  "provider_verified": false
}
```

Efectos: habilita el token vigente creado por API-033, guarda `sharing_records`, cambia a `ENVIADA` y aplica reemplazo solo si la versión anterior está en `ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO`. Si la anterior está `ACEPTADA|CONVERTIDA`, no se reemplaza y se registra `replacement_skipped_reason = PREVIOUS_ACCEPTED`. La respuesta idempotente nunca incluye `public_url` ni token completo. Errores: `409` si no está `EMITIDA` o no existe token vigente; `429` límite 10/min por tenant. No envía correo ni dispara Telegram automáticamente; la entrega manual no se declara verificada. El envío real por bot es API-051 y registra canal `TELEGRAM` con `provider_verified = true`.

### API-030 — Nueva versión

Request: `{"reason": "Ajuste solicitado por cliente"}`. Solo desde `ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO`; no se permite desde `ACEPTADA|CONVERTIDA|ANULADA|REEMPLAZADA`. Copia el último snapshot a borrador `version_number + 1` con sufijo `-vN` al emitir, sin PDF ni número propios hasta emisión. La versión anterior conserva su estado hasta que la nueva se registra como compartida y solo se marca `REEMPLAZADA` si está en estado reemplazable. Respuesta `201`.

### API-031 — Historial

Response incluye:

```json
{
  "versions": [],
  "events": [
    {"from": "EMITIDA", "to": "ENVIADA", "at": "...", "actor": "vendedor@empresa.com"}
  ]
}
```

### API-032 — PDF interno

`GET /api/v1/quotes/{id}/pdf` responde `application/pdf` con `Content-Disposition: attachment; filename="COT-2026-0001.pdf"`. `404` si no existe documento.

### API-033 — Crear/rotar enlace público

Request opcional: `{"reason": "LINK_LOST" | "USER_REQUEST"}`. Permitido desde `EMITIDA|ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO`.

Response `200`:

```json
{
  "quote_version_id": "9e1f...",
  "public_url": "https://app.example.com/c/c1J3...",
  "public_token_state": "DISABLED",
  "expires_at_action": "2026-12-09T23:59:59-05:00"
}
```

El token completo se devuelve **solo en esta respuesta**. No se usa `Idempotency-Key` y la respuesta no se cachea: cada llamada crea un token nuevo y revoca el anterior. Si la cotización está `EMITIDA`, el token queda deshabilitado hasta API-029; si ya está `ENVIADA|VISTA`, la rotación revoca el enlace anterior de inmediato, mantiene el estado comercial y exige auditoría `TOKEN_ROTATED` con motivo. Nunca se intenta recuperar el token desde `token_hash`.

### API-046 — Vista previa no oficial

`POST /api/v1/quotes/{id}/preview` responde `application/pdf` con marca de agua `PREVIEW` y cabecera `X-Document-Kind: PREVIEW`. No asigna número, no crea `quote_documents`, no modifica estado y no es oponible. Usa los datos mutables vigentes del borrador o la última versión; si la versión ya está emitida, muestra el snapshot congelado.

### API-047 — Consulta de auditoría

`GET /api/v1/audit-events?from=...&to=...&actor_id=...&action=...&entity_type=...&entity_id=...`. Solo `BUSINESS_ADMIN`. Devuelve `Page<AuditEvent>` del tenant, sin secretos ni PDFs. Sustituye cualquier acceso directo a `audit_logs`.

### API-049 — Generar enlace de vinculación de Telegram

`POST /api/v1/customers/{customer_id}/telegram/link` responde `201`:

```json
{
  "deep_link": "https://t.me/<bot>?start=<code>",
  "expires_at": "2026-11-28T23:59:59Z"
}
```

El `code` tiene 128 bits y solo su hash se persiste en `telegram_link_codes`; expira en 24 h y es de un solo uso. El enlace se entrega una sola vez y nunca se registra en auditoría, logs ni idempotencia. Cross-tenant responde `404`.

### API-050 — Desvincular cliente de Telegram

`DELETE /api/v1/customers/{customer_id}/telegram` responde `204`, marca `telegram_customer_links.status = NONE` y registra la auditoría `TELEGRAM_UNLINKED`. Cross-tenant responde `404`.

### API-051 — Enviar cotización por Telegram

Requiere `If-Match` y `Idempotency-Key`; exige cotización `EMITIDA` con PDF, cliente `LINKED` y token público activo (API-033 puede crear uno deshabilitado si no existe). Responde `200`:

```json
{
  "share_id": "9e1f...",
  "channel": "TELEGRAM",
  "delivered_at": "2026-11-27T15:30:00Z"
}
```

Envía `sendDocument` con el PDF oficial y un mensaje con botones `Aceptar`, `Rechazar` y `Solicitar ajuste`, más un botón URL «Ver en web». La URL pública viaja solo a Telegram: nunca a logs, auditoría ni respuesta cacheada. Registra `telegram_deliveries` y una compartición `TELEGRAM` con `provider_verified = true`, pasando a `ENVIADA` por la misma ruta de API-029. Fallo del proveedor → `502 telegram_delivery_failed` sin cambio de estado; repetir la misma idempotency key no reenvía.

### API-052 — Webhook de Telegram

`POST /telegram/webhook` solo existe cuando `TELEGRAM_MODE=webhook`. Valida el header `X-Telegram-Bot-Api-Secret-Token` con comparación constante; sin secreto válido responde `401`. Los `/start <code>`, callbacks y respuestas libres terminan en el mismo `PublicQuoteService.respond` que API-043, con `channel = TELEGRAM`, control de `chat_id`, expiración de 10 min para `telegram_pending_inputs` y `answerCallbackQuery` siempre. En modo `polling` el backend consume `get_updates` desde el `lifespan` con offset persistido en `telegram_state`.

### API-034 — Respuesta manual

Request: `{"type": "ACEPTAR", "channel": "TELEFONO", "occurred_at": "2026-11-24T15:30:00-05:00", "note": "Confirmado por teléfono"}`. Solo interno y solo desde `ENVIADA|VISTA`. Crea `responses` con `source: INTERNAL` y `provider_verified = 0`; actualiza estado. `409` si versión ya terminal.

### API-035 — Convertir a pedido

Request: `{"idempotency_key": "..."}` vía header. Respuesta `201` con `order_number`. `409` si no está `ACEPTADA` o si ya existe pedido para la versión.

### API-038 — Cambiar estado del pedido

Request: `{"state": "EN_PROCESO" | "COMPLETADO" | "CANCELADO", "reason": "Motivo obligatorio al cancelar"}`. Requiere `If-Match` e `Idempotency-Key`. Transiciones: `PENDIENTE → EN_PROCESO|CANCELADO`, `EN_PROCESO → COMPLETADO|CANCELADO`. `COMPLETADO` y `CANCELADO` son terminales; el motivo se persiste en `orders.cancellation_reason` y en `order_events`.

## 8. Contratos públicos

### API-041 — Consulta pública

Request: solo `token` en la ruta. Response:

```json
{
  "quote_number": "COT-2026-0001",
  "status": "ENVIADA",
  "customer_nombre": "Cliente S.A.S.",
  "issue_date": "2026-11-24",
  "valid_until": "2026-12-09T23:59:59-05:00",
  "lines": [],
  "totals": {},
  "conditions": "Pago contra entrega.",
  "can_respond": true,
  "can_request_adjustment": true
}
```

Reglas:

- Token inválido, revocado o expirado → `404` con mensaje neutral.
- Si `now > valid_until`, `can_respond = false`; lectura permitida hasta `expires_at_read`.
- Efecto lateral: registra `view_events`; si es primera vista válida, cambia `ENVIADA → VISTA`.
- No devuelve correo del cliente, vendedor interno ni `tenant_id`.
- Rate limit: 30/min por bucket de IP; exceso responde `429` con `Retry-After`.

### API-042 — Descarga pública

`GET /public/v1/quotes/{token}/pdf` responde `application/pdf` con el PDF oficial de la versión vigente. Token inválido, revocado o fuera de `expires_at_read` → `404`; rate limit de 30/min por bucket de IP. No registra vista calificable.

### API-043 — Respuesta pública

Request:

```json
{"type": "RECHAZAR", "note": "El precio excede presupuesto"}
```

Response `200`: `{"status": "RECHAZADA", "response_id": "..."}`. Requiere `Idempotency-Key`. Solo si `can_respond = true`. `409` si ya se respondió esa versión. Rate limit: 10/min por bucket de IP; exceso responde `429` con `Retry-After`.

### API-044 — Health

Response: `{"status": "ok", "version": "1.0.0"}`. Sin DB details ni secretos.

## 9. Reportes simples y duplicado

### API-039 — Conteos simples (P1)

Query: `?from=2026-11-01&to=2026-11-30&customer_id=...&seller_id=...&status=...`. Response:

```json
{
  "issued_versions": 12,
  "sent_versions": 10,
  "accepted_versions": 4,
  "rejected_versions": 2,
  "expired_versions": 1,
  "active_opportunity": {"amount": "12500000.00", "currency": "COP"},
  "orders_converted": 3
}
```

Reglas BR-010: conteos de actividad usan todas las versiones emitidas; valor vigente usa solo la última versión no `REEMPLAZADA|ANULADA|VENCIDA|RECHAZADA` por número base; pedidos se reportan aparte. No hay dashboards ni exportación CSV.

### API-040 — Duplicar cotización

Request: `{"include": ["lines", "conditions"], "note": "Copia para propuesta similar"}`. Requiere `Idempotency-Key`.

Respuesta `201`: nuevo `BORRADOR` con líneas y condiciones copiadas y recalculadas con reglas vigentes. No copia estado, respuesta, vistas, token, envío, `valid_until` ni número. El número se asignará al emitir.

## 10. Matriz de errores por operación crítica

| Operación | 401 | 403 | 404 | 409 | 412 | 429 |
|---|---|---|---|---|---|---|
| API-027 Anular | ✓ | ✓ | ✓ | Estado terminal | — | — |
| API-028 Emitir | ✓ | ✓ | ✓ | Estado inválido | Versión | — |
| API-029 Compartir | ✓ | ✓ | ✓ | Estado inválido o sin token | — | ✓ |
| API-030 Nueva versión | ✓ | ✓ | ✓ | Estado no elegible | — | — |
| API-033 Crear/rotar link | ✓ | ✓ | ✓ | Estado no elegible | — | ✓ |
| API-035 Convertir | ✓ | ✓ | ✓ | Duplicado/estado | — | — |
| API-038 Estado pedido | ✓ | ✓ | ✓ | Transición inválida | Versión/motivo | — |
| API-045 Activar/desactivar tenant | ✓ | ✓ | ✓ | — | — | — |
| API-048 Emitir reset token | ✓ | ✓ | ✓ | Usuario inactivo | — | ✓ |
| API-041 Consulta pública | — | — | Token inválido | — | — | ✓ |
| API-043 Respuesta pública | — | — | Token inválido | Ya respondida | — | ✓ |
| API-049 Vincular Telegram | ✓ | ✓ | Cliente ajeno/inexistente | Código inválido | — | — |
| API-050 Desvincular Telegram | ✓ | ✓ | Cliente ajeno/inexistente | — | — | — |
| API-051 Enviar por Telegram | ✓ | ✓ | Cotización ajena/inexistente | Cliente no vinculado o sin token | Versión | ✓ |
| API-052 Webhook Telegram | Secreto inválido | — | Modo no habilitado | Respuesta duplicada | — | ✓ |

El `404` de las filas internas también cubre acceso cross-tenant; el mensaje no revela si el recurso existe en otro tenant.

## 11. Seguridad transversal

- Todos los endpoints internos resuelven tenant desde sesión; parámetros `tenant_id` en body/query se ignoran y se registran como intento sospechoso.
- `Vendedor` solo ve recursos donde `seller_id = user.id`; `Admin` ve todos los del tenant.
- `PLATFORM_ADMIN` solo puede API-006 y API-045; no consulta datos de negocio.
- API-048 no usa `Idempotency-Key`: cada llamada emite un token nuevo y revoca el anterior; la URL se entrega manualmente y nunca se persiste en claro.
- El token del bot de plataforma solo se lee del entorno; `features.telegram_enabled` no habilita el proveedor real por sí sola.
- CSRF requerido en todos `POST/PATCH/DELETE` internos.
- Respuestas incluyen `Cache-Control: no-store` para datos internos y `private, max-age=300` para PDF público.
- `Referrer-Policy: no-referrer` evita fuga del token por navegación desde el portal público.

## 12. Generación de OpenAPI

En TASK-001 se generará `docs/api/openapi.yaml` desde FastAPI:

```bash
& ".\.venv\Scripts\python.exe" -c "from app.main import app; import yaml,json; p=app.openapi(); open('docs/api/openapi.yaml','w',encoding='utf-8').write(yaml.safe_dump(json.loads(json.dumps(p)), allow_unicode=True))"
```

El archivo resultante debe incluir `servers`, esquemas `Money`, `Totals`, `Problem`, `QuoteVersionView` y todos los endpoints de la sección 4.

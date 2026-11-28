---
document_id: DATA-MODEL-001
titulo: Modelo de datos de Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
architecture_ref: ARCH-001
version: 1.1
estado: PROPOSED
---

# Modelo de datos — Cotización Express

## 0. Changelog v1.1

- CR-012: se agregan `telegram_customer_links`, `telegram_link_codes`, `telegram_deliveries`, `telegram_pending_inputs` y `telegram_state`.
- `channel` incorpora `TELEGRAM`; las comparticiones por bot marcan `provider_verified = 1`.
- Se documentan `global_discount_bp` en `quote_versions` y `replacement_skipped_reason` en `quote_versions`/`state_events`.
- La semilla crea dos tenants con cotizaciones emitidas y tokens públicos deshabilitados; el bot se configura solo por entorno.

## 1. Convenciones generales

- Motor objetivo: **SQLite 3** en modo WAL, acceso mediante SQLAlchemy 2 y migraciones Alembic.
- Identificadores externos: `TEXT` con UUIDv4. Se exponen en API; nunca se usan como secuencia visual.
- Dinero: `INTEGER` en **centavos COP**. La capa de dominio usa `Decimal` y la API expone strings (`"192.78"`).
- Porcentajes: `INTEGER` en basis points (`1500` = 15.00 %). Evita decimales binarios.
- Tiempos: `TEXT` ISO-8601 UTC con sufijo `Z`. Presentación en `America/Bogota`.
- Borrado lógico: `deleted_at TEXT NULL`. Ninguna entidad de negocio se elimina físicamente.
- Auditoría común en entidades mutables: `created_at`, `created_by`, `updated_at`, `updated_by`, `deleted_at`.
- Todas las tablas de negocio incluyen `tenant_id TEXT NOT NULL`.
- Tablas inmutables no tienen columnas `updated_*`: `quote_snapshots`, `quote_documents`, `state_events`, `responses`, `view_events`, `audit_logs`.

## 2. Enumeraciones

```text
role:        PLATFORM_ADMIN | BUSINESS_ADMIN | SELLER
user_state:  ACTIVE | INACTIVE
quote_state: BORRADOR | EMITIDA | ENVIADA | VISTA | ACEPTADA | RECHAZADA | AJUSTE_SOLICITADO | VENCIDA | REEMPLAZADA | ANULADA | CONVERTIDA
order_state: PENDIENTE | EN_PROCESO | COMPLETADO | CANCELADO
channel:     MANUAL | WHATSAPP | TELEGRAM | OTRO
response:    ACEPTAR | RECHAZAR | AJUSTAR
actor_type:  USER | PUBLIC_TOKEN | SYSTEM
discount:    PERCENT | AMOUNT
tax:         PERCENT
sequence:    QUOTE | ORDER
```

Reglas de transición implementadas en `StateMachine`, no solo en la UI:

```text
BORRADOR          -> EMITIDA | ANULADA
EMITIDA           -> ENVIADA | ANULADA
ENVIADA           -> VISTA | ACEPTADA | RECHAZADA | AJUSTE_SOLICITADO | VENCIDA | REEMPLAZADA | ANULADA
VISTA             -> ACEPTADA | RECHAZADA | AJUSTE_SOLICITADO | VENCIDA | REEMPLAZADA | ANULADA
RECHAZADA         -> REEMPLAZADA | ANULADA
VENCIDA           -> REEMPLAZADA | ANULADA
AJUSTE_SOLICITADO -> REEMPLAZADA | ANULADA
ACEPTADA          -> CONVERTIDA
REEMPLAZADA       -> (terminal)
ANULADA           -> (terminal)
CONVERTIDA        -> (terminal)

ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO -> BORRADOR (vN)
```

Guardia de reemplazo: al compartir una versión nueva, solo la versión anterior en `ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO` puede pasar a `REEMPLAZADA`. Si está `ACEPTADA|CONVERTIDA|ANULADA|REEMPLAZADA`, se conserva el estado y se registra `replacement_skipped_reason` (CL-006).

## 3. Modelo conceptual

```mermaid
erDiagram
    TENANTS ||--o{ USERS : "tenant_id"
    TENANTS ||--o{ CUSTOMERS : "tenant_id"
    TENANTS ||--o{ CATALOG_ITEMS : "tenant_id"
    TENANTS ||--o{ QUOTE_BASES : "tenant_id"
    QUOTE_BASES ||--|{ QUOTE_VERSIONS : "base_id"
    QUOTE_VERSIONS ||--|| QUOTE_SNAPSHOTS : "version_id"
    QUOTE_VERSIONS ||--|{ QUOTE_LINES : "version_id"
    QUOTE_VERSIONS ||--o{ QUOTE_ADDITIONALS : "version_id"
    QUOTE_VERSIONS ||--|| QUOTE_DOCUMENTS : "version_id"
    QUOTE_VERSIONS ||--o{ PUBLIC_TOKENS : "version_id"
    QUOTE_VERSIONS ||--o{ SHARING_RECORDS : "version_id"
    QUOTE_VERSIONS ||--o{ STATE_EVENTS : "version_id"
    QUOTE_VERSIONS ||--o| ORDERS : "version_id"
    CUSTOMERS ||--o{ TELEGRAM_CUSTOMER_LINKS : "customer_id"
    CUSTOMERS ||--o{ TELEGRAM_LINK_CODES : "customer_id"
    QUOTE_VERSIONS ||--o{ TELEGRAM_DELIVERIES : "version_id"
    TELEGRAM_DELIVERIES ||--o{ TELEGRAM_PENDING_INPUTS : "delivery_id"
```

## 4. Tablas de identidad y tenant

### `tenants`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id` | TEXT | PK | UUID del tenant |
| `razon_social` | TEXT | NOT NULL | Nombre legal |
| `nit` | TEXT | NOT NULL | Identificación tributaria |
| `email_contacto` | TEXT | NOT NULL | Correo de contacto |
| `telefono_contacto` | TEXT | NULL | Teléfono para PDF/portal |
| `direccion` | TEXT | NULL | Dirección para PDF |
| `contacto_nombre` | TEXT | NULL | Nombre de contacto para PDF |
| `activo` | INTEGER | NOT NULL DEFAULT 1 | 0/1 |
| `created_at` | TEXT | NOT NULL | UTC ISO |
| `updated_at` | TEXT | NOT NULL | UTC ISO |

Índice: `UNIQUE(nit)`.

### `users`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id` | TEXT | PK | UUID |
| `tenant_id` | TEXT | NULL, FK `tenants.id` | NULL solo para `PLATFORM_ADMIN` |
| `email` | TEXT | NOT NULL | Normalizado a minúsculas |
| `password_hash` | TEXT | NOT NULL | Argon2id |
| `full_name` | TEXT | NOT NULL | Nombre visible |
| `role` | TEXT | NOT NULL | Ver enum `role` |
| `state` | TEXT | NOT NULL DEFAULT 'ACTIVE' | Ver enum `user_state` |
| `created_at`, `updated_at`, `deleted_at` | TEXT | — | Auditoría |

Índice: `UNIQUE(email)`. El email es globalmente único para todos los usuarios, incluidos `PLATFORM_ADMIN`, por lo que API-001 solo necesita email + password.

### `sessions`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id` | TEXT | PK | UUID |
| `user_id` | TEXT | NOT NULL, FK | Usuario dueño |
| `token_hash` | TEXT | NOT NULL, UNIQUE | SHA-256 del token opaco |
| `csrf_token_hash` | TEXT | NOT NULL | SHA-256 del CSRF |
| `expires_at` | TEXT | NOT NULL | TTL 8 h |
| `revoked_at` | TEXT | NULL | Logout |
| `created_at` | TEXT | NOT NULL | UTC ISO |

### `password_reset_tokens`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id` | TEXT | PK | UUID |
| `user_id` | TEXT | NOT NULL, FK | Usuario |
| `token_hash` | TEXT | NOT NULL, UNIQUE | SHA-256 |
| `expires_at` | TEXT | NOT NULL | 30 min |
| `used_at` | TEXT | NULL | Un solo uso |
| `issued_by` | TEXT | NULL, FK | Admin que emitió; NULL solo en seed |
| `created_at` | TEXT | NOT NULL | UTC ISO |

### `idempotency_records`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `scope` | TEXT | PK parte 1 | `TENANT:<id>` o `PUBLIC` |
| `idempotency_key` | TEXT | PK parte 2 | Hash de la clave del cliente/header; nunca en claro |
| `endpoint` | TEXT | NOT NULL | Identificador API |
| `request_hash` | TEXT | NOT NULL | Hash canónico del request |
| `status_code` | INTEGER | NOT NULL | Respuesta cacheada |
| `response_json` | TEXT | NOT NULL | Sin secretos ni URLs sensibles |
| `created_at`, `expires_at` | TEXT | NOT NULL | TTL 24 h |

### `login_attempts`

| Campo | Tipo | Restricción |
|---|---|---|
| `email_hash` | TEXT | PK parte 1; SHA-256 del email normalizado |
| `ip_bucket` | TEXT | PK parte 2 (`/24` o hash truncado) |
| `window_start` | TEXT | PK parte 3 |
| `attempt_count` | INTEGER | NOT NULL DEFAULT 0 |
| `blocked_until` | TEXT | NULL |

No se guarda email en claro ni IP completa. Este modelo es exclusivo de API-001; los intentos del portal usan `public_token_attempts`.

### `tenant_settings`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `tenant_id` | TEXT | PK, FK | Empresa |
| `logo_blob` | BLOB | NULL | PNG/JPG, máx. 2 MB |
| `logo_mime` | TEXT | NULL | `image/png` o `image/jpeg` |
| `primary_color` | TEXT | NOT NULL DEFAULT '#2563EB' | Hex |
| `days_valid` | INTEGER | NOT NULL DEFAULT 15 | Vigencia por defecto |
| `quote_prefix` | TEXT | NOT NULL DEFAULT 'COT' | Numeración |
| `order_prefix` | TEXT | NOT NULL DEFAULT 'PED' | Numeración |
| `conditions` | TEXT | NOT NULL DEFAULT '' | Texto PDF |
| `currency` | TEXT | NOT NULL DEFAULT 'COP' | Solo COP en v0.3 |
| `timezone` | TEXT | NOT NULL DEFAULT 'America/Bogota' | Solo America/Bogota |
| `conversion_enabled` | INTEGER | NOT NULL DEFAULT 1 | RF-019 |

## 5. Clientes y catálogo

### `customers`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta `(tenant_id, id)` | Tenant dueño |
| `nombre` | TEXT | NOT NULL | Razón/nombre |
| `nit` | TEXT | NULL | Identificación opcional |
| `identification_normalized` | TEXT | NULL | Identificación normalizada para unicidad |
| `email` | TEXT | NULL | Solo contacto interno |
| `telefono` | TEXT | NULL | Solo contacto interno |
| `direccion` | TEXT | NULL | Dirección |
| `created_*`, `updated_*`, `deleted_at` | TEXT | — | Auditoría |

Índice: `UNIQUE(tenant_id, identification_normalized)` donde `identification_normalized IS NOT NULL AND deleted_at IS NULL` (BR-022, AC-030). El campo `nit` se normaliza al guardar; `nombre` es obligatorio.

### `categories`

| Campo | Tipo | Restricción |
|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta |
| `name` | TEXT | NOT NULL |
| `position` | INTEGER | NOT NULL DEFAULT 0 |
| `deleted_at` | TEXT | NULL |

Índice: `UNIQUE(tenant_id, name)`.

### `catalog_items`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Ítem |
| `category_id` | TEXT | NULL, FK compuesta | Categoría |
| `sku` | TEXT | NOT NULL | Código interno |
| `name` | TEXT | NOT NULL | Descripción |
| `reference` | TEXT | NULL | Referencia comercial |
| `unit` | TEXT | NOT NULL DEFAULT 'unidad' | Unidad por defecto sugerida |
| `unit_price_cents` | INTEGER | NOT NULL >= 0 | Precio base |
| `default_tax_id` | TEXT | NULL, FK compuesta | Impuesto por defecto sugerido |
| `active` | INTEGER | NOT NULL DEFAULT 1 | Visible |
| `created_*`, `updated_*`, `deleted_at` | TEXT | — | Auditoría |

Índice: `UNIQUE(tenant_id, sku)`.

### `taxes`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Impuesto |
| `name` | TEXT | NOT NULL | Ej. IVA |
| `rate_bp` | INTEGER | NOT NULL >= 0 | Basis points |
| `active` | INTEGER | NOT NULL DEFAULT 1 | Vigente |
| `deleted_at` | TEXT | NULL | Borrado lógico |

## 6. Numeración y cotizaciones

### `numbering_sequences`

| Campo | Tipo | Restricción |
|---|---|---|
| `tenant_id` | TEXT | PK parte 1 |
| `year` | INTEGER | PK parte 2 |
| `kind` | TEXT | PK parte 3 (`QUOTE`/`ORDER`) |
| `next_value` | INTEGER | NOT NULL DEFAULT 1 |
| `updated_at` | TEXT | NOT NULL |

Actualización: `UPDATE ... SET next_value = next_value + 1 WHERE ...` dentro de `BEGIN IMMEDIATE`.

### `quote_bases`

Agrupa todas las versiones de una misma cotización.

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Base |
| `base_number` | INTEGER | NULL | Número visible sin prefijo/año; se asigna al emitir (BR-009) |
| `year` | INTEGER | NULL | Año de emisión; se asigna al emitir |
| `current_version_id` | TEXT | NULL | Versión vigente |
| `created_by` | TEXT | NOT NULL | Creador |
| `created_at`, `updated_at`, `deleted_at` | TEXT | — | Auditoría |

Índice: `UNIQUE(tenant_id, year, base_number) WHERE base_number IS NOT NULL AND year IS NOT NULL AND deleted_at IS NULL`. Varios borradores pueden tener `NULL` sin colisión.

### `quote_versions`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Versión |
| `base_id` | TEXT | NOT NULL, FK compuesta | Base |
| `version_number` | INTEGER | NOT NULL | 1, 2, 3… |
| `previous_version_id` | TEXT | NULL, FK | Versión origen |
| `status` | TEXT | NOT NULL | Ver enum `quote_state` |
| `customer_id` | TEXT | NOT NULL, FK compuesta | Cliente |
| `seller_id` | TEXT | NOT NULL, FK compuesta | Vendedor dueño |
| `issue_date` | TEXT | NULL | Fecha emisión |
| `share_date` | TEXT | NULL | Fecha compartición |
| `valid_until` | TEXT | NULL | UTC ISO; límite local 23:59:59 `America/Bogota` |
| `global_discount_bp` | INTEGER | NOT NULL DEFAULT 0 | Descuento global del borrador; 0 al emitir |
| `conditions` | TEXT | NOT NULL DEFAULT '' | Condiciones del borrador |
| `notes` | TEXT | NOT NULL DEFAULT '' | Observaciones internas del borrador |
| `first_viewed_at` | TEXT | NULL | Primera vista calificable (RF-012) |
| `last_viewed_at` | TEXT | NULL | Última vista calificable |
| `view_count` | INTEGER | NOT NULL DEFAULT 0 | Contador aproximado |
| `total_cents` | INTEGER | NOT NULL DEFAULT 0 | Total calculado |
| `version` | INTEGER | NOT NULL DEFAULT 1 | Optimistic lock |
| `created_*`, `updated_*`, `deleted_at` | TEXT | — | Auditoría |

Índices:
- `UNIQUE(tenant_id, base_id, version_number)`.
- `(tenant_id, seller_id, status)`.
- `(tenant_id, status, valid_until)` para job de vencimiento.

### `quote_snapshots`

Copia exacta e inmutable del contenido que se mostró/emitió.

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Snapshot |
| `quote_version_id` | TEXT | NOT NULL, FK compuesta, UNIQUE | Versión |
| `payload_json` | TEXT | NOT NULL | JSON canónico |
| `payload_sha256` | TEXT | NOT NULL | Integridad |
| `created_at` | TEXT | NOT NULL | UTC ISO |

Contenido mínimo de `payload_json`:

```json
{
  "quote_number": "COT-2026-0001",
  "version": 1,
  "customer": {"id": "...", "nombre": "...", "nit": "..."},
  "seller": {"id": "...", "nombre": "..."},
  "tenant": {
    "razon_social": "...",
    "nit": "...",
    "direccion": "...",
    "telefono_contacto": "...",
    "email_contacto": "...",
    "color": "#2563EB",
    "conditions": "..."
  },
  "issue_date": "2026-11-24",
  "valid_until": "2026-12-09T23:59:59-05:00",
  "lines": [],
  "additionals": [],
  "global_discount": {"type": "PERCENT", "value_bp": 500},
  "conditions": "Pago contra entrega.",
  "notes": "",
  "taxes": [],
  "totals": {"subtotal_cents": 0, "discount_cents": 0, "tax_cents": 0, "total_cents": 0}
}
```

### `quote_lines`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Línea |
| `quote_version_id` | TEXT | NOT NULL, FK compuesta | Versión |
| `catalog_item_id` | TEXT | NULL | Referencia histórica |
| `description` | TEXT | NOT NULL | Texto congelado |
| `unit` | TEXT | NOT NULL DEFAULT 'unidad' | Unidad de la línea |
| `quantity` | INTEGER | NOT NULL > 0 | Cantidad |
| `unit_price_cents` | INTEGER | NOT NULL >= 0 | Precio congelado |
| `discount_type` | TEXT | NOT NULL | `PERCENT`/`AMOUNT` |
| `discount_value` | INTEGER | NOT NULL >= 0 | bp o centavos |
| `tax_rate_bp` | INTEGER | NOT NULL DEFAULT 0 | Impuesto línea |
| `line_base_cents` | INTEGER | NOT NULL | Antes descuento |
| `line_discount_cents` | INTEGER | NOT NULL | Descuento |
| `line_tax_cents` | INTEGER | NOT NULL | Impuesto |
| `line_total_cents` | INTEGER | NOT NULL | Total línea |
| `position` | INTEGER | NOT NULL | Orden |

Índice: `(quote_version_id, position)`.

### `quote_additionals`

Igual estructura que `quote_lines`, sin `quantity` (se asume 1) y con `kind` (`AJUSTE`, `ENVIO`, `OTRO`), `taxable INTEGER NOT NULL` y `tax_rate_bp INTEGER NOT NULL DEFAULT 0`. Un adicional tiene máximo un impuesto; si `taxable = 0`, `tax_rate_bp = 0` y no aporta impuesto (BR-017, AC-003).

### `quote_documents`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Documento |
| `quote_version_id` | TEXT | NOT NULL, FK, UNIQUE | Versión oficial |
| `quote_number` | TEXT | NOT NULL | `COT-YYYY-NNNN` |
| `pdf_blob` | BLOB | NOT NULL | Bytes del PDF |
| `pdf_sha256` | TEXT | NOT NULL | Hash |
| `size_bytes` | INTEGER | NOT NULL | Tamaño |
| `generated_at` | TEXT | NOT NULL | UTC ISO |
| `template_version` | TEXT | NOT NULL DEFAULT 'v1' | Plantilla |

## 7. Compartición y portal público

### `public_tokens`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Token registry |
| `quote_version_id` | TEXT | NOT NULL, FK compuesta | Versión compartida |
| `token_hash` | TEXT | NOT NULL, UNIQUE | SHA-256 del token |
| `token_prefix` | TEXT | NOT NULL | 4 chars para logs/diagnóstico |
| `state` | TEXT | NOT NULL DEFAULT 'DISABLED' | `DISABLED`/`ENABLED`/`REVOKED` |
| `created_at` | TEXT | NOT NULL | Creado por API-033 o al emitir (RF-009) |
| `enabled_at` | TEXT | NULL | Activado por API-029; acceso público solo si no nulo |
| `rotated_at` | TEXT | NULL | Momento de rotación por API-033 |
| `rotation_reason` | TEXT | NULL | `LINK_LOST`/`USER_REQUEST`/`ISSUE` |
| `expires_at_read` | TEXT | NOT NULL | `valid_until + 30 días` (BR-013, CR-003) |
| `expires_at_action` | TEXT | NOT NULL | `valid_until` |
| `revoked_at` | TEXT | NULL | Anulación/reemplazo/rotación |
| `last_used_at` | TEXT | NULL | Auditoría |

Índices:
- `(tenant_id, quote_version_id)`.
- `UNIQUE(tenant_id, quote_version_id) WHERE state = 'ENABLED' AND revoked_at IS NULL`: máximo un token activo por versión.

El valor observable del token se devuelve una sola vez en API-033; solo `token_hash` se persiste. API-029 habilita el token vigente pero nunca devuelve la URL. No existe endpoint para reconstruirlo desde el hash.

### `public_token_attempts`

| Campo | Tipo | Restricción |
|---|---|---|
| `token_prefix` | TEXT | PK parte 1 |
| `ip_bucket` | TEXT | PK parte 2 (`/24` o hash truncado) |
| `window_start` | TEXT | PK parte 3 |
| `read_count` | INTEGER | NOT NULL DEFAULT 0 |
| `response_count` | INTEGER | NOT NULL DEFAULT 0 |

No se almacena IP completa.

### `sharing_records`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Registro |
| `quote_version_id` | TEXT | NOT NULL, FK | Versión |
| `actor_id` | TEXT | NOT NULL, FK | Usuario que compartió |
| `channel` | TEXT | NOT NULL | `MANUAL`/`WHATSAPP`/`TELEGRAM`/`OTRO` |
| `recipient` | TEXT | NULL | Dato libre introducido por usuario o `chat_id` del bot |
| `note` | TEXT | NULL | Observación |
| `shared_at` | TEXT | NOT NULL | UTC ISO |
| `provider_verified` | INTEGER | NOT NULL DEFAULT 0 | 0 en compartición manual; 1 cuando API-051 confirma entrega por Telegram |
| `message_id` | TEXT | NULL | `message_id` devuelto por Telegram |
| `replacement_skipped_reason` | TEXT | NULL | `PREVIOUS_ACCEPTED` cuando la versión anterior no se reemplaza |

### `view_events`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Evento |
| `quote_version_id` | TEXT | NOT NULL, FK | Versión |
| `occurred_at` | TEXT | NOT NULL | UTC ISO |
| `qualified` | INTEGER | NOT NULL | 1 si pasa filtro bot |
| `reason` | TEXT | NULL | `BOT_UA`/`OK` |

No se guarda IP ni User-Agent completo (AC-008 y privacidad).

### `responses`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Respuesta |
| `quote_version_id` | TEXT | NOT NULL, FK | Versión |
| `public_token_id` | TEXT | NULL, FK | Si vino del portal |
| `actor_id` | TEXT | NULL, FK | Si fue manual interno |
| `type` | TEXT | NOT NULL | `ACEPTAR`/`RECHAZAR`/`AJUSTAR` |
| `source` | TEXT | NOT NULL | `PORTAL`/`INTERNAL` |
| `channel` | TEXT | NOT NULL | `PORTAL`/`TELEFONO`/`WHATSAPP`/`PRESENCIAL`/`OTRO` |
| `note` | TEXT | NULL | Motivo/comentario; obligatorio para `RECHAZAR` y `AJUSTAR` |
| `occurred_at` | TEXT | NOT NULL | UTC ISO |
| `idempotency_key` | TEXT | NOT NULL, UNIQUE | Evita duplicados |

## 8. Estados, pedidos y auditoría

### `state_events`

| Campo | Tipo | Restricción |
|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta |
| `quote_version_id` | TEXT | NOT NULL, FK |
| `from_state` | TEXT | NULL |
| `to_state` | TEXT | NOT NULL |
| `actor_type` | TEXT | NOT NULL |
| `actor_id` | TEXT | NULL |
| `reason` | TEXT | NULL |
| `occurred_at` | TEXT | NOT NULL |
| `correlation_id` | TEXT | NOT NULL |

### `orders`

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Pedido |
| `order_number` | TEXT | NOT NULL | `PED-YYYY-NNNN` |
| `quote_version_id` | TEXT | NOT NULL, UNIQUE, FK | Una conversión por versión |
| `state` | TEXT | NOT NULL | Ver enum `order_state` |
| `cancellation_reason` | TEXT | NULL | Obligatorio si `state = CANCELADO` |
| `version` | INTEGER | NOT NULL DEFAULT 1 | Optimistic lock |
| `total_cents` | INTEGER | NOT NULL | Snapshot del total |
| `snapshot_json` | TEXT | NOT NULL | Cotización aceptada |
| `created_by` | TEXT | NOT NULL | Usuario interno |
| `created_at`, `updated_at`, `deleted_at` | TEXT | — | Auditoría |

### `order_events`

| Campo | Tipo | Restricción |
|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta |
| `order_id` | TEXT | NOT NULL, FK compuesta |
| `from_state`, `to_state` | TEXT | NULL / NOT NULL |
| `actor_id` | TEXT | NOT NULL |
| `reason` | TEXT | NULL | Obligatorio al cancelar |
| `occurred_at` | TEXT | NOT NULL |

### `audit_logs`

Append-only.

| Campo | Tipo | Restricción | Descripción |
|---|---|---|---|
| `id`, `tenant_id` | TEXT | PK compuesta | Evento |
| `actor_id` | TEXT | NULL | Usuario o `SYSTEM` |
| `actor_type` | TEXT | NOT NULL | `USER`/`PUBLIC_TOKEN`/`SYSTEM` |
| `action` | TEXT | NOT NULL | Ej. `QUOTE_ISSUED` |
| `entity_type` | TEXT | NOT NULL | Ej. `quote_version` |
| `entity_id` | TEXT | NOT NULL | UUID |
| `before_json` | TEXT | NULL | Sin secretos |
| `after_json` | TEXT | NULL | Sin secretos |
| `correlation_id` | TEXT | NOT NULL | Request ID |
| `occurred_at` | TEXT | NOT NULL | UTC ISO |

Filtro de logging: campos prohibidos en `*_json`: `password`, `password_hash`, `token`, `token_hash`, `csrf`, `session`, `authorization`.

### Tablas de Telegram (CR-012)

El token del bot solo existe en variables de entorno; nunca se persiste. El bot es único de plataforma.

| Tabla | Clave | Campos relevantes | Regla |
|---|---|---|---|
| `telegram_customer_links` | `(tenant_id, customer_id)` | `chat_id`, `telegram_username`, `status` (`NONE`/`PENDING`/`LINKED`/`BLOCKED`), `linked_at`, `blocked_at` | FK compuesta a `customers`; un cliente por tenant |
| `telegram_link_codes` | `id` | `tenant_id`, `customer_id`, `code_hash` UNIQUE, `expires_at`, `used_at`, `created_by` | Código de 128 bits con hash, 24 h, un solo uso |
| `telegram_deliveries` | `id` | `tenant_id`, `quote_id`, `quote_version_id`, `customer_id`, `chat_id`, `short_code` UNIQUE, `document_message_id`, `status` | FK compuesta a `quote_versions`; `short_code` no es el token público |
| `telegram_pending_inputs` | `chat_id` | `delivery_id`, `action`, `expires_at` | Entrada libre de 10 min; ≤500 caracteres validados en código |
| `telegram_state` | `key` | `value` | Estado global del poller (`offset`); sin `tenant_id` |

## 9. Índices y consultas críticas

| Consulta | Índice | Objetivo |
|---|---|---|
| Listado por vendedor y estado | `(tenant_id, seller_id, status, created_at DESC)` | Paginación estable |
| Cotizaciones por vencer | `(tenant_id, status, valid_until)` | Job diario |
| Historial de una base | `(tenant_id, base_id, version_number)` | Timeline |
| Búsqueda por número | `(tenant_id, quote_number)` en `quote_documents` | Localizar rápido |
| Token público | `UNIQUE(token_hash)` | Resolución sin exponer ID |
| Intento de login | `(email_hash, ip_bucket, window_start)` | Rate limit global |
| Idempotencia | `(scope, idempotency_key)` | Replay sin secretos |
| Auditoría por entidad | `(tenant_id, entity_type, entity_id, occurred_at)` | Trazabilidad |
| Enlace de vinculación | `UNIQUE(code_hash)` | `/start <code>` sin exponer el código |
| Entrega por bot | `UNIQUE(short_code)` | Callback sin token público |
| Cliente vinculado | `(tenant_id, customer_id)` | Comprobar `LINKED` antes de API-051 |

## 10. Reglas de integridad protegidas por código y pruebas

1. Ninguna inserción sin `tenant_id`.
2. Ninguna FK referencia un `tenant_id` distinto.
3. No se actualiza `quote_snapshots`, `quote_documents`, `state_events`, `responses`, `audit_logs`.
4. `quote_versions.status = EMITIDA|ENVIADA|...` exige `quote_documents` y `quote_snapshots` asociados.
5. `public_tokens.expires_at_action <= expires_at_read`.
6. Un `quote_version_id` solo puede tener un `orders` y un `quote_documents`.
7. `total_cents` debe coincidir con `payload_json.totals.total_cents`.
8. `pdf_sha256` debe coincidir con `sha256(pdf_blob)`.
9. Un `quote_version_id` solo puede tener un `public_tokens` en `ENABLED`.
10. `idempotency_records.response_json` no contiene `password`, `token`, `token_url`, `session`, `csrf` ni `authorization`.
11. `login_attempts` y `public_token_attempts` nunca almacenan secretos ni IP completa.
12. `orders.state = CANCELADO` exige `cancellation_reason` no vacío.
13. Borradores pueden tener `quote_bases.base_number/year = NULL`; emisión los asigna de forma atómica.

## 11. Migraciones y datos semilla

- Alembic revisiones numeradas; primera revisión crea esquema completo.
- Seed controlado para demostración (`scripts/seed.py`, idempotente):
  - 1 `PLATFORM_ADMIN`.
  - 2 tenants demo con Admin y Vendedor cada uno.
  - 1 categoría, 1 ítem, 1 impuesto, 1 cliente por tenant.
  - 1 cotización emitida por tenant con token público deshabilitado y PDF generado.
- El seed lee contraseñas solo de entorno y nunca crea enlaces de vinculación ni entregas de Telegram.

## 12. Exclusiones explícitas

- No hay tablas para correo automático, notificaciones configurables, analítica avanzada ni exportación masiva.
- No hay tabla de suscripciones/facturación.
- No hay `tasks_queue`: P0 resuelve todo de forma síncrona y transaccional.

---
id: PLAN-001-TELEGRAM
derivado_de: PLAN-001 v0.4 (CR-012)
status: APROBADO PARA CONSTRUIR
---

# Anexo Telegram — Cotización Express (CR-012)

> Forma parte de `plan.md` v0.4. En puntos de Telegram manda este anexo sobre SPEC-001 (CR-012). En todo lo demás, manda `plan.md`.

## 1. Por qué existe

El enunciado pide «distribución del documento mediante Telegram» y que el cliente «manifieste aceptación, rechazo o solicitud de ajuste». La SPEC v0.3 lo difería a P2 y el plan v0.3 solo dejaba atajos `t.me/share` (abren la app del usuario; no son integración). CR-012 lo promueve a **P0 en versión mínima**.

## 2. Alcance

**Incluye**
- Un bot de plataforma (un solo token).
- Vincular un cliente de un negocio con su chat de Telegram.
- Enviar la cotización por Telegram: PDF + resumen + botones.
- Que el cliente responda desde Telegram (aceptar, rechazar con motivo, solicitar ajuste), con el mismo efecto que el portal.
- Registro del envío y de la respuesta con canal `TELEGRAM`.

**No incluye (sigue P2):** avisos al vendedor por Telegram, un bot por negocio, comandos extra, recordatorios de vencimiento, correo, crear cotizaciones desde Telegram, grupos/canales.

El vendedor opera en la web. El portal `/c/{token}` sigue existiendo como respaldo y como botón «Ver en web».

## 3. Decisiones de diseño

| # | Decisión | Motivo |
|---|---|---|
| D1 | Bot único de plataforma; token en variable de entorno; el chat se vincula al **cliente** del negocio (no al negocio) | Cero configuración por negocio |
| D2 | **Long polling** (`getUpdates`) por defecto; webhook opcional (`TELEGRAM_MODE=webhook`) | Sin URL pública: funciona en laptop y en compose. Un solo proceso/worker |
| D3 | Sin dependencias nuevas: `httpx` contra la Bot API (si no está en runtime, ADR-012 de una línea) | Regla «sin dependencias sin ADR» |
| D4 | Puerto `TelegramPort` + `FakeTelegram` | CI nunca llama a `api.telegram.org` |
| D5 | Una sola ruta de respuesta: `PublicQuoteService.respond(..., channel)` (TASK-027) | Telegram es otro adaptador de entrada, no otra regla de negocio |
| D6 | `callback_data` usa un `short_code` propio, no el token público | Límite de 64 bytes y menos superficie |

## 4. Contrato nuevo (entra en C0 / TASK-001, antes de congelar G0)

| ID | Método y ruta | Quién | Resultado |
|---|---|---|---|
| API-049 | `POST /api/v1/customers/{id}/telegram/link` | Admin, Vendedor (CSRF) | `201 {deep_link, expires_at}`; el enlace se muestra una sola vez; regenerar invalida el código pendiente anterior; cross-tenant → 404 |
| API-050 | `DELETE /api/v1/customers/{id}/telegram` | Admin, Vendedor | `204`; desvincula; auditoría |
| API-051 | `POST /api/v1/quotes/{id}/share/telegram` (`Idempotency-Key`, `If-Match`) | Admin, Vendedor | `200 {share_id, channel:"TELEGRAM", delivered_at}`. Errores: `409 telegram_not_linked`, `409` estado no compartible, `502 telegram_delivery_failed`, `503 telegram_disabled` |
| API-052 | `POST /telegram/webhook` | Telegram | Solo con `TELEGRAM_MODE=webhook`; valida `X-Telegram-Bot-Api-Secret-Token`; sin cliente FE |

Cambios a esquemas existentes:
- `Customer.telegram = {status: NONE|PENDING|LINKED|BLOCKED, linked_at}`.
- API-005 (sesión) devuelve `features.telegram_enabled`.
- Canal de compartición y de respuesta: nuevo valor `TELEGRAM`.

## 5. Datos (todo en la migración 0001; TASK-004 lo documenta antes de TASK-003)

| Tabla | Campos clave |
|---|---|
| `telegram_customer_links` | `tenant_id`, `customer_id` (UNIQUE por tenant), `chat_id`, `telegram_username?`, `status`, `linked_at`, `blocked_at?` |
| `telegram_link_codes` | `tenant_id`, `customer_id`, `code_hash` (UNIQUE), `expires_at`, `used_at?`, `created_by` |
| `telegram_deliveries` | `tenant_id`, `quote_id`, `quote_version_id`, `customer_id`, `chat_id`, `short_code` (UNIQUE), `document_message_id`, `status`, `created_at` |
| `telegram_pending_inputs` | `chat_id` (PK), `delivery_id`, `action` (`reject`/`adjust`), `expires_at` |
| `telegram_state` | `key`, `value` (offset de `getUpdates`) |

Un mismo `chat_id` puede estar vinculado a clientes de distintos negocios; la unicidad es por `(tenant_id, customer_id)`.

## 6. Flujos

### 6.1 Vincular cliente (TASK-060 + TASK-062)
1. El vendedor abre la ficha del cliente y pulsa «Vincular por Telegram» (API-049).
2. La web muestra el enlace `https://t.me/<bot>?start=<code>` (una vez, con «copiar»). El código: 128 bits, solo hash en BD, vigencia 24 h, un solo uso.
3. El cliente abre el enlace y pulsa *Iniciar*. El bot recibe `/start <code>`.
4. Código válido → se guarda `chat_id` en el cliente de ese negocio y el bot responde: «Listo, {nombre}. Recibirás las cotizaciones de {negocio} por aquí.» Código inválido, vencido o usado → mensaje neutral, sin vincular.
5. La ficha pasa a `Vinculado` (la web consulta cada 5 s mientras el modal está abierto).

### 6.2 Enviar cotización (TASK-061 + TASK-062)
1. La cotización está emitida (número + PDF) y el cliente está `LINKED`. El vendedor pulsa «Enviar por Telegram» (API-051).
2. El servidor envía `sendDocument` con el PDF oficial y un mensaje con número, total y vigencia, con botones: `✅ Aceptar` · `❌ Rechazar` · `✏️ Solicitar ajuste` · `🔗 Ver en web` (botón URL con el enlace público).
3. Se registra `telegram_deliveries` y una compartición `TELEGRAM` con `verified=true` y `message_id`; el estado pasa a `ENVIADA` por la misma ruta de TASK-024.
4. Si Telegram falla: `502`, **sin cambio de estado**; reintentar con el mismo `Idempotency-Key` no duplica.

### 6.3 Respuesta del cliente por botones (TASK-061)
- `callback_data = ce:<ok|no|aj>:<short_code>` (≤ 64 bytes).
- **Aceptar** → el bot pide confirmación (Sí/No) para evitar toques accidentales → `respond(accept)`.
- **Rechazar / Solicitar ajuste** → el bot pide el texto con `ForceReply`; el siguiente mensaje de ese chat (≤ 500 caracteres, 10 min) es el motivo o comentario → `respond(reject|adjust)`.
- El `chat_id` del callback debe coincidir con el de la entrega; si no, se ignora.
- Cotización ya respondida, vencida, anulada o reemplazada → respuesta neutral; nunca se revelan datos de otras cotizaciones.
- Siempre se llama a `answerCallbackQuery`. Un doble toque es idempotente.
- Telegram no da acuse de lectura: «VISTA» sigue dependiendo del portal web (AC-007).

### 6.4 Errores de entrega
- `403` de Telegram (el cliente bloqueó el bot) → vínculo `BLOCKED`; la web muestra «el cliente debe volver a iniciar el bot» y ofrece regenerar el enlace.
- Timeouts → `502` con `correlation_id`.

## 7. Seguridad

- `TELEGRAM_BOT_TOKEN` solo por entorno; el redactor de logs oculta `bot<token>` en URLs y excepciones (extensión de TASK-029).
- Ni el token del bot ni el token público aparecen en logs, auditoría ni respuestas idempotentes. La URL pública solo viaja a Telegram.
- Cada update de Telegram resuelve su `tenant_id` desde el código o la entrega; ninguna consulta sin tenant.
- Rate limit por `chat_id` (reutiliza el rate limiter de TASK-026) y offset de `getUpdates` persistido para no reprocesar updates.
- Polling con un solo worker (`uvicorn --workers 1`); transacciones cortas por el riesgo `database is locked`.

## 8. Criterios de aceptación (plan-level)

| AC | Qué se verifica |
|---|---|
| AC-TG-001 | Código de un solo uso y 24 h; `/start` válido vincula al cliente del negocio correcto; código usado, vencido o inválido no vincula y responde neutral |
| AC-TG-002 | Emitir → enviar: llega PDF + botones; compartición `TELEGRAM` verificada y estado `ENVIADA`; cliente sin vínculo → `409`; fallo de Telegram → `502` sin cambio de estado; mismo `Idempotency-Key` no reenvía |
| AC-TG-003 | Aceptar (con confirmación), Rechazar (con motivo) y Ajuste (con comentario) producen el mismo efecto que API-043 con canal `TELEGRAM`; `chat_id` ajeno rechazado; doble toque idempotente; vencida/anulada/reemplazada → mensaje neutral |
| AC-TG-004 | Sin token del bot ni token público en logs, auditoría o idempotencia; aislamiento entre negocios |
| AC-TG-005 | Bot bloqueado → `BLOCKED` visible; desvincular funciona y deja auditoría |

Pruebas: `test_actg001_link`, `test_actg002_send`, `test_actg003_buttons`, `test_actg004_secrets`, `test_actg005_blocked_unlink`, todas sobre `FakeTelegram`. E2E de TASK-057 añade el escenario 6 (vincular → enviar → Aceptar). Prueba manual con bot real: paso obligatorio del guion `docs/demo.md`.

## 9. Recorte interno (solo si la velocidad lo exige; Telegram nunca se elimina)

1. Quitar los botones `Aceptar/Rechazar/Ajuste` y los callbacks: el mensaje lleva PDF + botón «Ver en web» y el cliente responde en el portal (ahorra ≈ 2.5 h-eq de TASK-061).
2. Quitar el modal con sondeo de estado: la ficha muestra el estado al recargar.
3. Quitar «Desvincular» y el manejo de `BLOCKED` (regenerar enlace basta).

**Mínimo no negociable:** vincular cliente + enviar PDF por Telegram con enlace al portal + registro `TELEGRAM` verificado.

## 10. Configuración y acciones humanas (hoy)

Variables: `TELEGRAM_ENABLED` (por defecto `false`), `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME`, `TELEGRAM_MODE` (`polling`|`webhook`, por defecto `polling`), `TELEGRAM_WEBHOOK_SECRET` (solo webhook). Con `TELEGRAM_ENABLED=false`, API-051 responde `503 telegram_disabled` y la web oculta el botón.

**Acción humana (5 min, hoy):**
1. En Telegram, abrir `@BotFather` → `/newbot` → elegir nombre y usuario (termina en `bot`).
2. Guardar el token **solo** en el `.env` local (nunca en el repositorio ni en el chat con los agentes).
3. Instalar Telegram en el celular con el que harás la demo y probar el enlace de vinculación.

## 11. Ampliación CR-013 — Telegram como interfaz principal

La instrucción posterior del solicitante amplía el alcance de CR-012 y reemplaza las exclusiones incompatibles del §2: los usuarios del negocio deben poder completar el flujo desde Telegram. Para las tareas visuales se reutiliza la SPA como Telegram Mini App; no se duplica la lógica de negocio en el bot.

- El bot publica un botón de menú y `/start` abre la Mini App en un origen público HTTPS.
- La primera autenticación ocurre dentro de la Mini App con las credenciales del usuario. El backend valida `initData` y vincula la cuenta autenticada al chat; las aperturas siguientes crean una sesión desde `initData` firmado.
- `/nueva`, `/mis_cotizaciones` y `/configurar` ofrecen accesos directos a las rutas de la Mini App sujetas a los mismos permisos del backend.
- La Mini App conserva las pantallas existentes para perfil, usuarios, catálogo, clientes, cotizaciones, PDF, pedidos e informes. El bot conserva las respuestas y la entrega de cotizaciones.
- No se considera cumplido el uso desde Telegram si `TELEGRAM_MINI_APP_URL` no está configurada con HTTPS. Para desarrollo local se requiere un túnel HTTPS al frontend.

### Criterios de aceptación CR-013

| AC | Qué se verifica |
|---|---|
| AC-TG-006 | `/start` y el botón de menú abren la Mini App configurada; `/nueva` y `/configurar` abren la ruta apropiada. |
| AC-TG-007 | Primer inicio de sesión desde la Mini App vincula únicamente la cuenta autenticada; `initData` inválido no autentica; sesión posterior se establece con cookies HttpOnly y CSRF. |
| AC-TG-008 | Las funciones de la SPA están disponibles dentro de Telegram y continúan sujetas a roles y aislamiento por tenant del backend. |

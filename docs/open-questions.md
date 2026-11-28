# Registro de Preguntas Abiertas - Cotización Express

## Preguntas Resueltas

- **OPEN-Q-001** — ¿Multi-tenant o una instancia por negocio?
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Multi-tenant con base de datos compartida y esquema compartido (`tenant_id` en todas las tablas).
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-002** — ¿Una moneda o varias? ¿Idiomas?
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Una moneda por cotización (moneda base del tenant). Interfaz y documentos en español en MVP con textos externalizados (i18n).
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-003** — Reglas de vencimiento de cotización.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** `issue_date` y `valid_until` fijados al enviar. Vence automáticamente a las 23:59:59 del `valid_until` (zona horaria del tenant) mediante job diario y verificación al consultar. Una cotización vencida no se puede aceptar.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-004** — Reglas de conversión a Pedido / Orden de servicio.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Crea una entidad `Order` independiente con copia congelada (snapshot) del contenido. Solo desde estado `Aceptada`. Conversión única idempotente. Cotización pasa a `Convertida` (solo lectura).
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-005** — Integración Telegram: ¿Bot centralizado o por negocio?
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Bot centralizado de la plataforma. Aislamiento por token de contexto / enlace seguro.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-006** — Canales de distribución en MVP.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Telegram + Enlace público seguro + Descarga de PDF (Obligatorios). Correo electrónico (Opcional/Secundario si tiempo lo permite). WhatsApp fuera de MVP.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-007** — Evidencia de estado "Vista".
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Se activa cuando el cliente carga el enlace web público. Se filtran user-agents de bots/previsualizaciones. Si se envía solo PDF directo, se mantiene en `Enviada`.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-008** — Manejo de Solicitud de Ajuste.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Inmutabilidad de cotización enviada. La solicitud de ajuste crea una versión nueva (v2, v3) como borrador vinculado con sufijo `-v2` y `previous_version_id`; la versión anterior pasa a `Reemplazada` solo cuando la nueva es enviada.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-009** — Nivel de impuestos y descuentos.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Descuentos por línea y global prorrateado. Impuestos por línea sobre base neta. Costos adicionales como líneas especiales. Orden de cálculo matemático estricto.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-010** — Métricas No Funcionales y Capacidad.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** 100 tenants, 1.000 usuarios, 50-100 usuarios concurrentes, p95 API < 500ms, PDF < 5s, disponibilidad 99.5%.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-011** — Permisos del Vendedor sobre cotizaciones de otros vendedores.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** El Vendedor ve y edita solo sus cotizaciones; el Administrador ve y administra todas del tenant.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-012** — Personalización visual del PDF en el MVP.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Plantilla única con logo y color corporativo configurables por tenant.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-013** — Política de eliminación de clientes y productos históricos.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Solo borrado lógico; los registros vinculados a cotizaciones se anulan y conservan para histórico y reportes.
  - **Fecha de resolución:** 2026-11-23

---

- **OPEN-Q-014** — Seguridad del enlace público.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Token opaco de al menos 256 bits, almacenado como hash, con expiración 24 horas después del `valid_until`, revocación y limitación de tasa de peticiones.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-015** — Privacidad, retención y respaldos.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Consentimiento para datos personales, referencia de Ley 1581 de Colombia, retención de cinco años para auditoría y PDF oficial, anonimización posterior y respaldos diarios con recuperación a un punto en el tiempo de treinta días.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-016** — Alta de tenants y usuarios.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** El Administrador de Plataforma crea tenants y su primer Administrador del Negocio; este último gestiona usuarios y roles dentro del tenant.
  - **Fecha de resolución:** 2026-11-23

- **OPEN-Q-017** — Notificaciones y abstracción de canales.
  - **Estado:** Resuelta [DECISIÓN APROBADA]
  - **Decisión:** Proveedor de canal abstracto; Telegram y enlace público obligatorios, correo opcional. Todo envío y notificación queda registrado con canal, destinatario, resultado, fecha y reintentos; el Vendedor es notificado de aceptación, rechazo, ajuste y vencimiento.
  - **Fecha de resolución:** 2026-11-23

---

## Gobernanza de la SPEC

- `docs/spec.md` versión `v1.0`, estado `FROZEN`, aprobada por **Natalia** el 2026-11-23.
- Todas las preguntas registradas están resueltas y reflejadas en la sección 16 de `docs/spec.md`.
- Las decisiones agregadas durante la revisión integral fueron resueltas por el agente con el mejor criterio y aprobadas dentro de la SPEC `v1.0`.

---

## Preguntas Abiertas Pendientes

Ninguna.

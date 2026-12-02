---
id: SPEC-001
nombre: Cotización Express
version: v0.3
status: FROZEN
approved_by: Product Owner 
approval_date: 2026-11-23
source_version: v0.2
review_owner: Product Owner
---

## 1. Objetivo
Proporcionar una solución multi-tenant para que distintos tipos de negocios elaboren, administren, calculen, distribuyan y hagan seguimiento de cotizaciones comerciales, con cálculos auditables, formato de documento consistente e historial inmutable de cada propuesta.

### Enmienda vigente CR-013 — Telegram como interfaz principal

La Product Owner amplió el alcance: Telegram es la interfaz principal para los usuarios del negocio, mediante el bot y la Mini App reutilizando la SPA. Esta enmienda prevalece sobre las prioridades, exclusiones y referencias a Telegram como P2 en esta versión congelada; el backend conserva las reglas de negocio, autenticación, autorización, validación y persistencia. El cliente puede recibir cotizaciones por Telegram y responder aceptar, rechazar o solicitar ajustes. La Mini App requiere una URL HTTPS pública configurada; el portal web público sigue disponible como alternativa.

## 2. Contexto

**Fecha objetivo de entrega del baseline:** jueves 3 de diciembre de 2026.
[CONFIRMADO] Muchos negocios preparan cotizaciones manualmente en documentos o mensajes dispersos, lo que genera errores de cálculo, formatos inconsistentes, pérdida del historial y fallas en el seguimiento.
[CONFIRMADO] Cotización Express no sustituye un sistema contable ni de facturación electrónica; cubre el flujo comercial previo a la venta y la conversión inicial a pedido u orden de servicio.
[BASELINE DELEGADO] Se consolidan decisiones de producto para una entrega cercana. Las decisiones técnicas corresponden a Architecture Agent; las validaciones legales no se presumen resueltas. La usuaria ratificó este baseline y autorizó congelarlo el 23-11-2026. A partir de este punto, los cambios requieren control de cambios.

## 3. Alcance y priorización

### 3.1 Alcance del producto

Cotización Express permite a negocios gestionar el ciclo de cotización: configuración, usuarios, catálogo, clientes, elaboración, cálculo, emisión de documento, compartir/registrar envío, consulta, respuesta, versionado, vencimiento, conversión básica a pedido, consulta e historial.

### 3.2 Baseline de entrega — jueves 3 de diciembre de 2026

Por autorización de la Product Owner en conversación del 23-11-2026, esta revisión toma decisiones de producto para reducir ambigüedades y priorizar una entrega cercana. El baseline fue **ratificado y congelado por la Product Owner el 23-11-2026**.

| Prioridad | Funcionalidad | Decisión para la entrega |
|---|---|---|
| P0 — imprescindible | Tenant y aislamiento; login; roles Admin de negocio/Vendedor; clientes; catálogo; borradores; líneas y cálculos; PDF; numeración; emisión; compartir/registrar envío; enlace público de lectura; respuesta portal y manual; estados; versionado; vencimiento; conversión básica a pedido (creación del pedido en estado Pendiente); listado/búsqueda; auditoría esencial | Debe ser el flujo funcional de extremo a extremo |
| P1 — si hay capacidad | Configuración de logo/colores; resumen de indicadores simples; ciclo del pedido (EnProceso/Completado/Cancelado); registro de vistas aproximado; notificación interna sencilla | No bloquear P0. Si no se termina, se documenta como pendiente |
| P2 — posterior a entrega | Telegram; correo saliente automático; centro de notificaciones configurable; detección avanzada de bots; exportación CSV; analítica/reportes avanzados; gestión de retención automatizada; integraciones adicionales | Excluido de la entrega del 03-12-2026 |

### 3.3 Incluido en el producto (alcance general)

Tenant y roles; catálogo y clientes; cotización y cálculo; documento PDF; numeración/versiones; enlace público; respuestas; vencimiento; pedido básico; búsqueda; historial y auditoría; reportes simples. Las integraciones automáticas y funcionalidades P2 se implementan en fases posteriores.

### 3.4 Límites

No sustituye contabilidad, facturación electrónica, pagos, inventario, despacho, CRM completo ni firma digital certificada. Un pedido es el registro comercial básico derivado de una cotización aceptada. Telegram, email automático, API oficial de WhatsApp y analítica avanzada no forman parte de la entrega del 03-12-2026.

### 3.5 Supuestos de planificación

- Fecha objetivo: jueves 3 de diciembre de 2026; no se asume disponibilidad de trabajo fuera del horario normal.
- El MVP busca demostrar un flujo coherente y verificable, no desplegar todas las capacidades del producto futuro.
- Architecture Agent y Planning Agent deben respetar P0 y reportar riesgos de plazo; no añadir funciones por iniciativa propia.
- Si una función P0 excede la capacidad, debe solicitarse una decisión de recorte antes de reemplazarla por una solución improvisada.
- Secuencia sugerida: 23 nov revisión del baseline; 24 nov arquitectura; 25 nov plan/backlog y contratos; 26–30 nov implementación por bloques; 1 dic integración; 2 dic pruebas/fixes; 3 dic entrega y demostración. Planning Agent debe ajustar esta secuencia con capacidad real y señalar desviaciones desde el primer plan.

## 4. Actores y permisos

| Actor | Permisos baseline | Límites |
|---|---|---|
| Administrador de Plataforma | Crear tenant, crear primer Administrador del Negocio, activar/desactivar tenant y administrar configuración global mínima | No consulta cotizaciones, clientes ni documentos de negocio salvo soporte excepcional autorizado y auditado |
| Administrador del Negocio | Administrar usuarios del tenant; configurar catálogo, impuestos, descuentos y condiciones; consultar y gestionar clientes existentes y cotizaciones de todo el tenant; registrar respuestas manuales; anular; crear versiones; convertir cotizaciones aceptadas; consultar pedidos, listados y auditoría | No registra clientes ni crea cotizaciones iniciales; no accede a otro tenant; documentos emitidos no se editan |
| Vendedor/Asesor | Registrar y actualizar clientes; crear/editar borradores propios; usar catálogo y descuentos configurados; finalizar, emitir, registrar envío, consultar y duplicar sus cotizaciones; registrar respuestas externas; crear versiones y convertir si está habilitado | Solo cotizaciones propias. No gestiona usuarios, catálogo ni configuración del negocio |
| Cliente | Consultar cotización mediante token público válido; descargar PDF; aceptar, rechazar o solicitar ajuste mientras sea elegible | No necesita cuenta; no ve otras cotizaciones ni modifica conceptos/valores |
| Proceso del sistema | Vencimiento programado y tareas idempotentes mínimas | Registra actor de sistema y resultado; no suplanta usuarios |

### 4.1 Matriz de permisos

| Acción | Plataforma | Admin negocio | Vendedor |
|---|---|---|---|
| Crear tenant/primer admin | Sí | No | No |
| Gestionar usuarios del tenant | No, salvo soporte autorizado | Sí | No |
| Configurar negocio/catalogo | Configuración global | Sí | No |
| Ver cotizaciones | No por defecto | Todas del tenant | Propias |
| Crear/editar borrador | No | Todas del tenant | Propias |
| Emitir/registrar envío | No | Todas del tenant | Propias |
| Registrar respuesta manual | No | Todas del tenant | Propias |
| Anular | No | Todas del tenant | Propias |
| Versionar | No | Cotizaciones elegibles del tenant | Propias elegibles |
| Convertir a pedido | No | Cotizaciones aceptadas del tenant | Propias aceptadas |
| Consultar pedidos/auditoría | No por defecto | Todo el tenant | Solo vinculados a cotizaciones propias; auditoría global no disponible |

Todo permiso se valida en backend. La respuesta ante recurso ajeno debe ser no reveladora (p. ej., 404). Las acciones privilegiadas se auditan.

## 5. Requisitos funcionales

- **RF-001 — Configuración del tenant (MVP):** el Administrador del Negocio configura razón social, identificación, dirección/contactos, logo, color, días de vigencia, prefijo/consecutivo, impuestos, porcentajes de descuento permitidos, condiciones y habilitación de conversión a pedido. Los porcentajes se guardan como presets; el vendedor solo puede aplicar los presets configurados, no porcentajes arbitrarios ni descuentos de monto fijo. Una lista vacía deshabilita descuentos para vendedores. La moneda es COP, la precisión 2 decimales y zona horaria America/Bogota fijas en el MVP. Los cambios aplican a nuevas cotizaciones; documentos emitidos conservan snapshot.
- **RF-002 — Usuarios, autenticación y tenants:** la Plataforma crea tenant y primer Administrador; el Administrador del Negocio gestiona usuarios y roles disponibles. Los usuarios internos deben autenticarse. La creación, activación, desactivación y recuperación de acceso quedan registradas.
- **RF-003 — Catálogo:** administrar categorías, productos y servicios con referencia, descripción, unidad, precio, impuesto predeterminado y estado activo/inactivo. Conceptos inactivos no se ofrecen en nuevos borradores, pero se conservan en históricos.
- **RF-004 — Clientes:** registrar/consultar personas y empresas con nombre/razón social obligatorio e identificación, contacto y dirección opcionales. La identificación, cuando exista, debe ser única dentro del tenant. Baja lógica; conservar snapshots históricos.
- **RF-005 — Constructor:** crear y editar borradores con cliente, líneas de catálogo o ad-hoc, cantidad, unidad, precio, impuesto, descuentos por línea, descuento global, costos adicionales, condiciones y observaciones. Debe permitir eliminar/reordenar líneas antes de emisión.
- **RF-006 — Cálculo:** recalcular subtotal, descuentos, descuento global prorrateado, bases gravables, impuestos, adicionales y total conforme a BR-004. Mostrar desglose y errores de validación; no aceptar cálculos inválidos.
- **RF-007 — Vista previa y documento:** generar vista previa no oficial; al emitir, generar documento oficial inmutable con número, fecha de emisión, vencimiento, datos del negocio/cliente, conceptos, cantidades, valores, descuentos, impuestos, adicionales, total, condiciones y observaciones. La cotización pasa a Emitida; PDF síncrono para MVP. Logo/formato configurados se aplican según restricciones.
- **RF-008 — Numeración:** asignar número base al emitir, consecutivo único por tenant/año, formato `PREFIJO-AAAA-NNNN`, con sufijo de versión cuando aplique. Los números emitidos no se reutilizan; un borrador que no se emite no consume número.
- **RF-009 — Enlace público:** generar token al emitir, pero habilitar acceso solo al registrar la compartición (estado Enviada) y en estados permitidos; mostrar solo lectura y permitir respuestas válidas. No exponer borradores ni Emitidas no compartidas. Token protegido, expirado y revocable conforme RF-025.
- **RF-010 — Vinculación Telegram (P2, fuera de entrega 03-12-2026):** permitir que el usuario inicie el bot por enlace profundo y vincule chat_id con un cliente/contacto de tenant, tras consentimiento. Registrar fecha, estado y revocación de consentimiento. El bot no envía mensajes a chats que no lo hayan iniciado o no estén vinculados.
- **RF-011 — Envío/compartición (MVP manual; automatización P2):** desde Emitida, permitir compartir enlace y descargar/compartir PDF manualmente; el usuario registra la compartición (canal, fecha y destinatario opcional) y la cotización pasa a Enviada, habilitando el token. Si no se comparte, permanece Emitida y puede reintentarse o anularse. Telegram y correo automático quedan fuera de la entrega 03-12-2026. No declarar entregado por una mera generación de enlace.
- **RF-012 — Evidencia de consulta:** registrar first_viewed_at, last_viewed_at y contador de vistas calificadas del enlace público. Filtrar conocidos bots/previsualizadores; presentar “Vista” como indicador aproximado, no evidencia concluyente de lectura.
- **RF-013 — Respuesta en portal:** con token válido, permitir aceptar, rechazar (motivo obligatorio) o solicitar ajuste (comentario obligatorio). Registrar fecha/hora, canal, token asociado y evidencia técnica mínima; el uso de IP/UA requiere finalidad, retención y acceso definidos en privacidad.
- **RF-014 — Respuesta manual:** permitir al vendedor registrar respuesta recibida fuera del portal (p. ej., teléfono, WhatsApp, presencial), estado, canal, fecha/hora, nota/motivo y actor que registra. No se considera que el sistema haya verificado identidad del cliente.
- **RF-015 — Versionado:** crear borrador de nueva versión ligado a la anterior y al número base, con consecutivo. Solo desde estados elegibles. Al registrar compartición de la nueva versión (Enviada), la anterior pasa a Reemplazada; emitir sin compartir no reemplaza la anterior. Historial y documentos previos permanecen.
- **RF-016 — Vigencia:** calcular vencimiento al emitir conforme días configurados y zona horaria/fecha de negocio. Ejecutar vencimiento programado e idempotente y evaluar estado al acceder o responder. Una vencida no se acepta; para continuar debe crearse nueva versión.
- **RF-017 — Conversión a pedido:** permitir convertir una cotización Aceptada una sola vez, si tenant habilita, con snapshot completo, origen, número y fecha. Operación atómica; impedir doble conversión.
- **RF-018 — Pedido:** administrar número, consulta, historial y estados Pendiente, En proceso, Completado y Cancelado. Reglas de transición y actor deben estar definidas; pedido no implica factura ni inventario.
- **RF-019 — Consulta:** listar/buscar por número base o versión, cliente, vendedor, estado, fechas y rango de valor; mostrar detalle, documentos y timeline de eventos dentro del permiso del usuario.
- **RF-020 — Duplicar:** crear borrador copiando líneas/condiciones seleccionadas; no copiar estado, respuesta, evidencia de vista, tokens, envío, fecha/valid_until ni número. Recalcular con reglas actuales y advertir cambios relevantes.
- **RF-021 — Anulación:** anular cotización en estados elegibles (incluida Emitida no compartida) con motivo obligatorio y actor. Es terminal, revoca enlace y bloquea respuesta, compartición y conversión. Debe quedar historial; no borrar el documento emitido.
- **RF-022 — Reportes:** generar reportes por rango de fechas, cliente, vendedor, estado y valor. Definir métricas y filtros de versión para evitar duplicados. Los estados perdidos/rechazados/vencidos se diferencian de aceptados/convertidos; pedido se reporta separado.
- **RF-023 — Auditoría (MVP esencial):** registrar actor, tenant, fecha/hora, acción, entidad, identificador, estado anterior/nuevo y cambios comerciales relevantes para acciones críticas. No registrar contraseñas, tokens completos ni secretos. Auditoría no editable desde UI ordinaria.
- **RF-024 — Retención y eliminación:** permitir baja lógica de clientes/conceptos; preservar referencias/snapshots históricos. Aplicar política de retención, anonimización y eliminación de datos personales cuando proceda, incluidos criterios sobre backups y obligaciones legales.
- **RF-025 — Token público:** generar token opaco de al menos 256 bits de entropía, almacenar hash, revocar, limitar intentos y expirarlo según política (propuesta: hasta 24 horas después del vencimiento de la cotización). Token inválido/expirado/revocado no revela datos ni permite acciones.
- **RF-026 — Seguridad:** autenticación interna, HTTPS, control de acceso por tenant/rol, protección de sesión, recuperación de contraseña, manejo seguro de secretos y redacción de datos sensibles en logs.
- **RF-027 — Privacidad:** informar finalidad y registrar consentimiento cuando corresponda. En MVP las solicitudes de consulta, actualización, supresión y revocación se reciben y tramitan mediante proceso manual documentado; no se implementa portal automatizado de derechos. Ley 1581 se considera referencia para revisión jurídica, no declaración automática de cumplimiento.
- **RF-028 — Notificaciones (P2, fuera de entrega 03-12-2026):** notificar a destinatarios configurados por eventos definidos (respuesta, ajuste, rechazo, aceptación, vencimiento, PDF listo, fallos/reintentos relevantes). Preferencias, canales y destinatarios configurables; registrar resultado y evitar duplicados.
- **RF-029 — Respaldo/recuperación:** realizar respaldos y recuperación dentro de los objetivos RNF-005; documentar y ejecutar pruebas de restauración. Frecuencia y mecanismo deben cumplir RPO; respaldo diario por sí solo no garantiza RPO de una hora.
- **RF-030 — Configuración de notificaciones (P2, fuera de entrega 03-12-2026):** el Administrador del Negocio puede habilitar/deshabilitar canales y seleccionar destinatarios/eventos; los canales disponibles y sus requisitos se muestran. Si no hay canal configurado, la acción se informa como no enviada y queda registro.
- **RF-031 — Historial de emisión y entrega:** mostrar separado estado comercial (Borrador, Emitida, Enviada y respuesta) y registro de compartición (pendiente, compartida manualmente), con fecha, canal y actor; no confundir compartición registrada con entrega verificada ni apertura. Los estados de proveedor se implementan en P2.
- **RF-032 — Exportación de reportes (P2, fuera de entrega 03-12-2026):** exportar resultados filtrados a formato acordado (propuesta: CSV) respetando permisos, filtros y reglas de conteo. Esta capacidad queda sujeta a priorización MVP.

## 6. Requisitos no funcionales

Los objetivos siguientes se dimensionan para el MVP y son verificables en un entorno acordado; no representan SLA de producción.

- **RNF-001 — Aislamiento:** ningún actor accede a datos de otro tenant por interfaz, API, búsqueda, enlace, exportación o reporte. Pruebas de acceso cruzado obligatorias.
- **RNF-002 — Rendimiento MVP:** en entorno de prueba acordado, operaciones ordinarias de lectura/guardado/calculación deberán responder en p95 ≤ 1 s excluyendo PDF y servicios externos. El equipo reportará ambiente, dataset, concurrencia y resultados; este valor es objetivo inicial, no SLA.
- **RNF-003 — PDF:** una cotización típica debe generar PDF en ≤ 10 s en entorno de prueba. Si supera ese tiempo, debe mostrar estado/error y permitir reintento sin duplicar emisión ni número.
- **RNF-004 — Capacidad inicial:** probar al menos 10 tenants, 50 usuarios registrados y 20 usuarios concurrentes con dataset de prueba. Los resultados y limitaciones se documentan; el escalado superior queda para fase posterior.
- **RNF-005 — Recuperación:** respaldo al menos diario y prueba de restauración antes de entrega. RPO objetivo 24 h y RTO objetivo 8 h para MVP; deben documentarse evidencia y limitaciones. Mejoras posteriores pueden reducirlos.
- **RNF-006 — Idioma y formato:** MVP en español; fechas y números en formato Colombia, moneda COP. Textos de interfaz no deben estar incrustados en reglas de negocio.
- **RNF-007 — Token público:** token aleatorio de al menos 256 bits, almacenar hash, revocación, expiración, rate limit básico y respuesta no reveladora ante token inválido.
- **RNF-008 — Auditoría:** registrar eventos críticos append-only desde la aplicación; acceso restringido; no registrar contraseñas, tokens completos ni secretos.
- **RNF-009 — Privacidad:** minimizar datos, informar finalidad, limitar acceso y aplicar eliminación/anonimización según política. La revisión de cumplimiento legal es una tarea pendiente y no se declara certificación.
- **RNF-010 — Entrega manual:** compartir PDF/enlace y registrar envío debe funcionar sin proveedor externo; no atribuir al sistema prueba de entrega/lectura.
- **RNF-011 — Usabilidad:** errores y validaciones claros en español; formularios críticos navegables con teclado y contraste suficiente; no se exige certificación WCAG para la entrega, pero se revisan barreras principales.
- **RNF-012 — Consistencia:** emitir, responder, convertir, anular y versionar deben evitar duplicados y estados inválidos ante doble clic o reintento. Deben verificarse con pruebas.

## 7. Reglas de negocio

- **BR-001 — Tenant:** toda operación autenticada se restringe al tenant del usuario. Las consultas públicas solo muestran la cotización asociada al token válido.
- **BR-002 — Snapshot:** cada cotización emitida conserva datos de negocio/cliente, moneda, precisión, condiciones, líneas, impuestos, descuentos, valores calculados y fechas. Cambios posteriores no alteran históricos.
- **BR-003 — Inmutabilidad:** una cotización emitida no se edita; las modificaciones se hacen creando versión nueva. El PDF oficial permanece como evidencia de lo emitido.
- **BR-004 — Cálculo (baseline):** cantidad > 0; precio unitario y adicionales ≥ 0; descuentos no negativos ni superiores a su base; descuentos de línea y global solo pueden usar porcentajes entre 0–100 % configurados por el administrador. El descuento global se aplica sobre subtotal neto de descuentos de línea, excluye adicionales y se distribuye proporcionalmente entre líneas con base positiva. Adicionales se configuran como gravados/no gravados. Cada línea y adicional tiene máximo un impuesto. Base gravable se calcula después de descuentos; impuesto sobre base; total suma bases + impuestos + adicionales + impuestos de adicionales. No hay retenciones. Redondeo HALF_UP a 2 decimales en cada línea/importe. El residuo de prorrateo se asigna a la línea de mayor base; empate por orden de visualización. Si base total es cero, descuento global debe ser cero; se rechaza si no. No se permiten totales negativos.
- **BR-005 — Vista:** en MVP se registra una vista básica del enlace público, con contador y primera/última fecha; puede incluir previews automáticos. No se usa para inferir lectura cierta ni para transiciones comerciales obligatorias. Detección de bots avanzada queda P2.
- **BR-006 — Vigencia:** default 15 días calendario; Administrador del Negocio puede modificarlo para futuras cotizaciones. Zona horaria `America/Bogota`; cotización válida hasta las 23:59:59 de la fecha de vencimiento. Respuesta y conversión requieren estar dentro de vigencia, excepto una aceptación válida registrada antes del vencimiento.
- **BR-007 — Conversión:** solo Aceptada, no anulada ni reemplazada, conversión habilitada; máximo un pedido por cotización; creación atómica.
- **BR-008 — Versiones:** v1 y siguientes comparten número base y sufijo `-vN`; solo una versión comercial puede estar activa por base. Crear o emitir versión no afecta la anterior. Al registrar compartición de la nueva, la anterior pasa a Reemplazada y su token se invalida para responder. No se crea versión desde Emitida, Aceptada, Convertida, Anulada o Reemplazada; se permite desde Enviada, Vista, Rechazada, Vencida o AjusteSolicitado.
- **BR-009 — Numeración:** número base único por tenant y año, asignado al emitir. No se reutiliza tras emisión, aunque luego se anule o no se comparta. Versiones comparten base. Formato `PREFIJO-AAAA-NNNN`; sufijo `-v2`, `-v3` para revisiones.
- **BR-010 — Reportes MVP:** lista/filtros y conteos simples. Para actividad e historial se cuentan todas las versiones emitidas; para valor comercial vigente se toma solo la última versión no Reemplazada/Anulada del número base, excluyendo Vencida/Rechazada de la métrica de oportunidad activa; las métricas de aceptadas, rechazadas y vencidas se cuentan por estado/versión. Pedido y conversión se reportan aparte; no sumar valor de pedido al de cotización. Dashboards y exportación no se entregan.
- **BR-011 — Respuesta manual:** Admin o vendedor autorizado registra respuesta externa en cotización Enviada/Vista, con tipo, fecha, canal y motivo/comentario obligatorio cuando aplique. El sistema no verifica identidad del cliente.
- **BR-012 — Canales:** MVP soporta compartir manualmente enlace y PDF (descarga/copia). El usuario registra que compartió, canal, destinatario opcional y fecha; queda etiquetado “registrado por usuario, no verificado por proveedor”. Telegram y email automático se posponen.
- **BR-013 — Token público:** token nunca aparece en logs; acceso inválido/expirado/revocado no revela datos. Rate limit básico. Token se invalida si cotización es Anulada o Reemplazada. Token de lectura podrá permanecer hasta 30 días después de vencimiento; acciones solo hasta `valid_until`.
- **BR-014 — Baja:** clientes y catálogo se desactivan (baja lógica); no se eliminan físicamente desde UI si están referenciados. Snapshots conservan contenido histórico.
- **BR-015 — Retención:** no se fija un plazo legal ficticio. MVP conserva datos mientras tenant esté activo y no implementa eliminación automática; solicitud de supresión/anonimización se evalúa según política y obligaciones legales, que deben revisarse antes de producción.
- **BR-016 — Pedido:** número propio, snapshot de cotización, estados Pendiente→EnProceso→Completado o Cancelado. Cancelado y Completado son terminales. No factura, no reserva inventario ni genera despacho.
- **BR-017 — Impuestos adicionales:** adicional tiene monto no negativo, indicador gravado y tarifa si aplica; no se aplican retenciones.
- **BR-018 — Reemplazo:** versión previa pasa a Reemplazada únicamente cuando se registra compartición de la nueva versión (transición a Enviada).
- **BR-019 — Anulación:** motivo obligatorio; estado terminal; invalida token y bloquea respuesta/compartición/conversión. No elimina documento.
- **BR-020 — Auditoría:** registrar actor, tenant, evento, fecha, estado previo/nuevo y datos mínimos de cambios; nunca secretos.
- **BR-021 — Idempotencia/concurrencia:** repetir acción no duplica número, pedido, respuesta ni cambio comercial. En acciones simultáneas incompatibles solo una transición se confirma; la otra recibe conflicto.
- **BR-022 — Cliente:** nombre/razón social obligatorio; identificación, email, teléfono y dirección opcionales. Identificación normalizada única por tenant cuando se suministra.

## 8. Máquina de estados

### 8.1 Estados de cotización

| Estado | Significado |
|---|---|
| Borrador | Editable; no tiene número base ni documento oficial |
| Emitida | Número asignado, PDF oficial y snapshot congelados; aún no se registra compartición; token deshabilitado |
| Enviada | Emitida y compartición registrada por usuario |
| Vista | Enviada y enlace público ha sido abierto; indicador no concluyente |
| Aceptada | Aceptación en portal o registrada manualmente |
| Rechazada | Rechazo registrado; motivo requerido |
| AjusteSolicitado | Cliente/vendedor solicita cambio; comentario requerido |
| Vencida | Se superó la vigencia sin aceptación/rechazo |
| Reemplazada | Se emitió una versión posterior de la misma cotización base |
| Anulada | Retirada por usuario autorizado; terminal |
| Convertida | Se creó pedido desde cotización aceptada; terminal comercial |

### 8.2 Transiciones

| Origen | Acción | Destino | Actor/condición |
|---|---|---|---|
| Borrador | Emitir documento | Emitida | Usuario autorizado; valida, asigna número, fechas, snapshot y PDF oficial; token queda deshabilitado |
| Emitida | Registrar compartición | Enviada | Usuario confirma que compartió enlace/PDF; registra canal/fecha/destinatario opcional y activa token |
| Emitida | Reintentar compartir | Emitida | No cambia estado ni genera nuevo número/PDF; permite copiar enlace/descargar |
| Enviada | Vista calificable | Vista | Automático al abrir enlace; indicador aproximado |
| Enviada/Vista | Aceptar | Aceptada | Cliente con token o registro manual autorizado; antes del vencimiento |
| Enviada/Vista | Rechazar | Rechazada | Motivo obligatorio; portal o registro manual |
| Enviada/Vista | Solicitar ajuste | AjusteSolicitado | Comentario obligatorio; portal o registro manual |
| Enviada/Vista | Vencer | Vencida | Al superar `valid_until` sin respuesta final; job o validación al acceder |
| Enviada/Vista/Rechazada/Vencida/AjusteSolicitado | Crear versión | Borrador (vN) | Usuario autorizado; conserva la anterior hasta emitir nueva versión |
| Nueva versión Borrador | Emitir documento | Emitida (vN) | Emite PDF y sufijo; versión anterior permanece activa |
| Emitida (vN) | Registrar compartición | Enviada (vN) | Versión anterior pasa a Reemplazada; token previo se invalida para responder |
| Borrador/Emitida/Enviada/Vista/Rechazada/Vencida/AjusteSolicitado | Anular | Anulada | Usuario autorizado; motivo; revoca token. No permite anular Convertida |
| Aceptada | Convertir | Convertida | Tenant habilitado; transacción crea un pedido único |
| Aceptada/Convertida/Anulada/Reemplazada | Crear versión | — | No permitido |
| Reemplazada/Anulada/Convertida | Acciones comerciales | — | No permitido; solo lectura histórica |

No se usa `PendienteEnvio`. Se separan `Emitida` (documento oficial congelado, aún no compartido) y `Enviada` (compartición registrada). Si falla la generación de PDF, permanece Borrador y no consume número.

### 8.3 Estados del pedido

| Origen | Acción | Destino | Condición |
|---|---|---|---|
| Pendiente | Iniciar | EnProceso | Usuario autorizado |
| Pendiente/EnProceso | Cancelar | Cancelado | Motivo; actor |
| EnProceso | Completar | Completado | Usuario autorizado |
| Completado/Cancelado | Otras transiciones | — | Terminales |

### 8.4 Reglas generales

- Toda transición registra evento, actor, fecha/hora, estado origen/destino y motivo si aplica.
- El estado comercial y los intentos de compartir se registran por separado.
- Acción inválida no modifica datos y devuelve conflicto.
- Los estados y transiciones de esta tabla son la fuente única; RF, BR, flujos y AC deben concordar.

## 9. Flujos principales

### Flujo 1 — Crear y emitir cotización
1. Vendedor inicia sesión y selecciona cliente o crea uno.
2. Agrega líneas del catálogo o conceptos manuales, cantidades, precios, descuentos e impuestos; el sistema valida y recalcula.
3. Guarda como Borrador y permite editar.
4. Solicita emitir; sistema valida campos y cálculos, asigna número, fecha y vencimiento, congela snapshot y genera PDF oficial. Cotización pasa a Emitida y token permanece deshabilitado.
5. Si generación falla, conserva Borrador, no asigna número y muestra error/reintento.
6. Usuario comparte enlace/PDF y registra la compartición (canal, fecha y destinatario opcional). Cotización pasa a Enviada y el token se activa; la entrega no es verificada por proveedor. Si no se comparte, queda Emitida; se puede reintentar o anular.

### Flujo 2 — Respuesta pública
1. Cliente abre enlace válido.
2. Sistema verifica token, cotización y vigencia; registra una vista aproximada.
3. Cliente puede aceptar, rechazar (motivo) o solicitar ajuste (comentario) si la cotización está Enviada/Vista y vigente.
4. Sistema registra evento y cambia estado; notificación automática queda fuera de MVP.

### Flujo 3 — Respuesta manual
1. Admin/Vendedor autorizado recibe respuesta externa.
2. Selecciona cotización y registra respuesta, canal, fecha/hora y motivo/comentario.
3. Sistema valida permiso y estado, actualiza estado y audita actor.

### Flujo 4 — Versionar
1. Usuario crea versión desde cotización elegible.
2. Se copia contenido comercial a nuevo Borrador; no se copia estado, token, vista, respuesta ni envío.
3. Al emitir versión nueva, conserva número base, añade sufijo, y la anterior pasa a Reemplazada.

### Flujo 5 — Convertir a pedido
1. Admin/Vendedor autorizado convierte cotización Aceptada si el tenant lo habilita.
2. Sistema crea pedido único con snapshot y número independiente.
3. Cotización pasa a Convertida; pedido inicia Pendiente.

### Flujo 6 — Consultar y reportar
1. Usuario consulta listado según permiso, filtros y búsqueda.
2. Se muestran cotizaciones/versiones, estados, fechas, cliente, vendedor, total e historial.
3. MVP ofrece conteos simples; reportes avanzados/exportaciones se posponen.

## 10. Flujos alternativos y excepciones

- **A1 — Ajuste/versionado:** desde estado elegible se crea vN en Borrador; la anterior no cambia al crearla. Cuando vN se emite con éxito, la anterior pasa a Reemplazada y enlace viejo muestra aviso o redirige sin permitir responder sobre la versión anterior.
- **A2 — Rechazo:** portal o registro manual; motivo obligatorio; estado Rechazada; notificación configurada.
- **A3 — Vencimiento:** job y evaluación de consulta aplican Vencida de manera idempotente. Respuesta posterior se rechaza; crear versión es opción disponible.
- **A4 — Respuesta manual:** vendedor registra respuesta con fecha/canal y evidencia opcional; se informa que la identidad no fue verificada por el portal.
- **A5 — Fallo al generar PDF:** no emitir ni asignar número; permanecer Borrador; permitir reintento sin duplicados. La compartición manual fallida no cambia estado comercial hasta que usuario la registra como realizada.
- **A6 — Revocación:** token revocado deja de revelar datos/permitir respuestas inmediatamente. Nuevo token solo con autorización y registro.
- **A7 (P2) — Telegram no vinculado o consentimiento revocado:** no enviar; mostrar acción de vinculación; registrar razón sin reintentos inútiles.
- **A8 — PDF fallido o lento:** mostrar estado de generación; no permitir compartir documento incompleto; retry no duplica emisión ni número.
- **A9 — Doble acción concurrente:** aceptación vs. versionado, conversión vs. cancelación o doble conversión; una sola transición válida y el otro actor recibe conflicto.
- **A10 — Compartición manual:** al copiar enlace/descargar PDF y confirmar “Registrar como compartida”, guardar canal, actor y fecha; no atribuir entrega/lectura verificadas.

## 11. Casos límite

- **CL-001:** acción de aceptar justo en límite de vigencia; comparar timestamp con regla timezone y bloquear si expiró.
- **CL-002:** bot/preview carga enlace; no cambia a Vista ni incrementa métrica calificable.
- **CL-003:** precio, impuesto, descripción, logo o condición de catálogo/configuración cambia luego de emisión; documento y snapshot no cambian.
- **CL-004:** dos usuarios convierten simultáneamente; un solo pedido.
- **CL-005:** enlace de versión reemplazada; no permite respuesta en versión antigua.
- **CL-006:** aceptación y creación de versión concurrentes; una operación válida según orden transaccional, sin doble estado.
- **CL-007:** token expirado/revocado/incorrecto; respuesta no revela información.
- **CL-008:** sin líneas, total inválido, cantidad <=0, precio negativo o descuento fuera de límites; no finaliza.
- **CL-009:** concepto inactivo en borrador; se puede conservar según política de borradores pero no añadir en nuevo; al finalizar validar elegibilidad.
- **CL-010:** cambio de moneda/zona horaria; cotizaciones existentes conservan snapshot.
- **CL-011:** bases de línea cero con descuento global; no divide por cero; valida o informa sin cálculo ambiguo.
- **CL-012:** logo formato/tamaño no admitido; rechaza y explica.
- **CL-013:** fallo de generación de PDF; no asignar número ni emitir; permanecer Borrador y permitir reintento sin duplicados.
- **CL-014:** cliente sin identificación; regla de identificación opcional debe confirmarse.
- **CL-015:** vendedor desactivado; sus cotizaciones quedan disponibles al Administrador; acceso del vendedor revocado.
- **CL-016:** tenant desactivado; bloquear autenticación/acciones comerciales según política, sin borrar históricos.
- **CL-017 (P2):** reintento de webhook o envío automático; no duplicar evento comercial ni pedido.
- **CL-018:** descuentos/ impuestos de cero, 100 %, tarifas cero o precisión monetaria de 0 decimales; aplicar redondeo definido.
- **CL-019:** supresión de datos personales con cotizaciones históricas/backup; aplicar política de anonimización sin romper integridad documental.
- **CL-020:** reporte con v1/v2, aceptada, rechazada, vencida, convertida, anulada; no duplicar métricas ni ocultar pérdidas.

## 12. Criterios de aceptación

### 12.0 Clasificación para entrega

- **P0:** AC-001–012, AC-014–016, AC-018–021, AC-027–031, AC-032–033, AC-037–039, AC-043. (AC-013 y AC-046 solo si se entrega el ciclo de pedido P1.)
- **P1:** AC-007 (vista aproximada), AC-013/046 (ciclo de pedido), AC-017 (conteos simples), AC-022 (revisión de privacidad), AC-026 (restauración documentada), AC-034 (capacidad básica), AC-035 (revisión de internacionalización), AC-036 (revisión de seguridad/configuración).
- **P2:** AC-023–025, AC-040–042, AC-044–045 (Telegram, canales/notificaciones automáticos, reportes avanzados/exportación y supresión/anonimización automatizada).
- **P2/posterior:** AC-023, AC-024, AC-025, AC-041, AC-042, exportación CSV de AC-044, automatización de notificaciones y Telegram/email.

Si un AC incluye un canal o funcionalidad P2, la prueba se pospone sin bloquear los requisitos P0 equivalentes de compartir manualmente, respuesta y auditoría.

**AC-001: Cálculo con descuento global porcentual y redondeo**
- **Dado** una cotización con un ítem de precio unitario COP 100,00, cantidad 2, un preset de descuento por línea del 10 %, impuesto 19 % y descuento global del 10 %,
- **Cuando** se calcula,
- **Entonces** subtotal bruto = 200,00; descuento de línea = 20,00; base previa a descuento global = 180,00; descuento global = 18,00; base gravable = 162,00; impuesto = 30,78; total = 192,78. Se aplica HALF_UP a dos decimales.
- **Cubre:** RF-006, BR-002, BR-004, BR-017

**AC-002: Prorrateo determinista y prevención de división por cero**
- **Dado** una cotización con descuento global porcentual y tres líneas cuyo prorrateo deja residuo,
- **Cuando** se calcula,
- **Entonces** el residuo se asigna a la línea de mayor base; empate por orden visible; la suma prorrateada coincide con el descuento global en precisión de moneda. Si todas las bases son cero, el descuento global no se admite y el cálculo devuelve validación, sin división por cero.
- **Cubre:** RF-006, BR-004

**AC-003: Costos adicionales con y sin impuesto**
- **Dado** un costo adicional gravado y otro no gravado,
- **Cuando** se calcula el total,
- **Entonces** solo el gravado aporta impuesto y el total incluye ambos costos conforme a BR-004.
- **Cubre:** RF-005, RF-006, BR-017

**AC-004: Emisión y PDF oficial**
- **Dado** una cotización Borrador válida,
- **Cuando** el usuario emite,
- **Entonces** el sistema asigna número base, fecha y vencimiento, congela snapshot, genera PDF oficial y pasa a Emitida; al registrar compartición pasa a Enviada y activa token. Si falla PDF, permanece Borrador y no consume número.
- **Cubre:** RF-007, RF-008, BR-003, BR-009

**AC-005: Numeración por tenant y año**
- **Dado** dos tenants y cotizaciones emitidas en años distintos,
- **Cuando** se emiten,
- **Entonces** cada tenant usa consecutivo independiente por año, formato de prefijo definido y un borrador no emitido no consume número; una cotización emitida y luego anulada no libera su número.
- **Cubre:** RF-008, BR-009

**AC-006: Validación de estados y transiciones**
- **Dado** cotizaciones en Borrador, Emitida, Enviada, Vista, Aceptada, Rechazada, AjusteSolicitado, Vencida, Reemplazada, Anulada y Convertida,
- **Cuando** se ejecuta cada transición permitida y se intentan transiciones no permitidas (incluida aceptación desde Borrador, Vencida, Reemplazada o Anulada),
- **Entonces** solo se permiten las transiciones de sección 8; se registra actor/fecha y las inválidas no modifican datos y devuelven conflicto.
- **Cubre:** RF-013–RF-016, RF-021, BR-006, BR-018, BR-019, BR-021

**AC-007: Vista con evidencia y métricas**
- **Dado** una cotización Enviada,
- **Cuando** un bot de previsualización abre el enlace y después lo hace un navegador real,
- **Entonces** el bot no cambia el estado, el navegador lo cambia a Vista y se registran `first_viewed_at`, `view_count` y `last_viewed_at`, con aviso de indicador aproximado en la interfaz.
- **Cubre:** RF-012, BR-005

**AC-008: Respuesta del cliente en el portal**
- **Dado** una cotización Enviada/Vista y un enlace vigente,
- **Cuando** el cliente acepta, rechaza con motivo o solicita ajuste con comentario,
- **Entonces** el sistema aplica la transición correspondiente y guarda timestamp, evento y referencia del token sin almacenar el token completo; IP/UA no se recopilan en el MVP.
- **Cubre:** RF-013

**AC-009: Respuesta manual del vendedor**
- **Dado** una cotización Enviada y una aceptación recibida por teléfono,
- **Cuando** el Vendedor la registra indicando canal y fecha,
- **Entonces** la cotización pasa a Aceptada y el registro identifica al Vendedor y el canal.
- **Cubre:** RF-014, BR-011

**AC-010: Versionado consistente**
- **Dado** una cotización en estado elegible para versión,
- **Cuando** se crea vN, se emite y luego se registra compartición,
- **Entonces** vN nace Borrador con relación al número base y `previous_version_id`; al emitir pasa a Emitida, la anterior conserva estado; al registrar compartición de vN la anterior pasa a Reemplazada; no se permite versionar Emitida, Aceptada, Convertida, Anulada o Reemplazada.
- **Cubre:** RF-015, BR-008, BR-018, BR-021

**AC-011: Vencimiento por tarea y por consulta**
- **Dado** una cotización Enviada cuyo `valid_until` terminó sin aceptación previa,
- **Cuando** la tarea programada no se ejecuta y luego se consulta o responde,
- **Entonces** el sistema evalúa la fecha, marca Vencida, bloquea respuesta y conversión, y permite crear versión si el usuario tiene permiso. Una cotización aceptada válidamente antes del vencimiento puede convertirse después.
- **Cubre:** RF-016, BR-006

**AC-012: Conversión única**
- **Dado** una cotización Aceptada con conversión activada,
- **Cuando** se convierte dos veces,
- **Entonces** se crea un solo pedido con snapshot, la cotización queda Convertida y el segundo intento es rechazado.
- **Cubre:** RF-017, BR-007, BR-016

**AC-013: Ciclo del pedido**
- **Dado** un pedido creado,
- **Cuando** pasa a En proceso y luego a Completado o Cancelado,
- **Entonces** conserva su numeración, su snapshot y no genera factura ni asiento contable.
- **Cubre:** RF-018, BR-016

**AC-014: Listado, búsqueda e historial**
- **Dado** varias cotizaciones del tenant,
- **Cuando** se busca por número, cliente, vendedor, estado, fecha o valor,
- **Entonces** se muestran los resultados permitidos al rol y el historial de estados de cada cotización.
- **Cubre:** RF-019, RF-016

**AC-015: Duplicar cotización**
- **Dado** una cotización existente,
- **Cuando** se duplica,
- **Entonces** se crea un Borrador con conceptos y condiciones copiados, sin respuestas ni envíos, y con un número nuevo al finalizar.
- **Cubre:** RF-020

**AC-016: Anular una cotización emitida o enviada**
- **Dado** una cotización Emitida o Enviada,
- **Cuando** el Vendedor la anula con motivo,
- **Entonces** pasa a Anulada, deja de poder aceptarse y el motivo queda en la auditoría.
- **Cubre:** RF-021, BR-019

**AC-017 (P1): Conteos simples sin doble conteo**
- **Dado** un número base con v1 Reemplazada y v2 activa, además de cotizaciones Rechazadas, Vencidas, Aceptadas, Convertidas y Anuladas,
- **Cuando** se consultan conteos simples por estado,
- **Entonces** el sistema muestra las versiones/estados de forma diferenciada, no duplica el valor de oportunidad activa por versiones reemplazadas, conserva el histórico y mantiene pedidos/conversiones como métricas separadas. Los reportes analíticos detallados quedan P2.
- **Cubre:** RF-022, BR-008, BR-010

**AC-018: Auditoría**
- **Dado** acciones de creación, envío, respuesta y conversión,
- **Cuando** se consulta la auditoría del tenant,
- **Entonces** cada acción muestra usuario, fecha, tenant, acción y valores anteriores y nuevos, sin registros sobrescritos.
- **Cubre:** RF-023, RNF-008, BR-015

**AC-019: Baja lógica de datos referenciados**
- **Dado** un cliente o concepto asociado a cotizaciones/pedidos históricos,
- **Cuando** se solicita su desactivación,
- **Entonces** deja de aparecer en nuevos registros, se conserva el histórico/snapshot y no se elimina físicamente desde UI. El proceso de supresión legal/retención automatizada no forma parte del MVP.
- **Cubre:** RF-003, RF-004, RF-024, RNF-009, BR-014, BR-015

**AC-020: Enlace público y token**
- **Dado** una cotización emitida y token vigente, y también tokens inválidos, expirados y revocados,
- **Cuando** se accede o se excede el límite configurado,
- **Entonces** el token válido muestra únicamente la cotización autorizada; el inválido no revela datos; token tiene ≥256 bits de entropía, se almacena como hash, expiración/revocación se aplican y el rate limit bloquea sin afectar acceso interno.
- **Cubre:** RF-009, RF-025, RNF-007, BR-013

**AC-021: Autenticación y seguridad de acceso**
- **Dado** usuarios internos, sesiones, secretos y recursos de tenant,
- **Cuando** se prueban acceso sin autenticación, rol insuficiente, sesión expirada, HTTP, intento de acceso cruzado y revisión de logs/configuración,
- **Entonces** accesos no autorizados se bloquean, comunicaciones usan HTTPS, secretos no aparecen en código/logs/respuestas, y los permisos se aplican en backend además de interfaz.
- **Cubre:** RF-026, RNF-001

**AC-022 (P1/revisión previa a producción): Aviso de privacidad y minimización**
- **Dado** que se capturan datos personales de clientes,
- **Cuando** se revisa el MVP,
- **Entonces** se informa finalidad, se recopilan solo campos necesarios y el equipo documenta revisión de política de privacidad; los procedimientos completos de acceso/supresión/anonimización son posteriores y esta prueba no certifica cumplimiento legal.
- **Cubre:** RF-027, RNF-009

**AC-023 (P2): Vinculación de Telegram**
- **Dado** una persona que no ha iniciado el bot,
- **Cuando** el sistema intenta enviarle un mensaje,
- **Entonces** no lo envía; tras abrir el enlace profundo y dar consentimiento se guarda el chat_id y el envío es posible.
- **Cubre:** RF-010, BR-012

**AC-024 (P2): Envío automático y registro de canales**
- **Dado** un envío por Telegram y otro por correo opcional,
- **Cuando** uno falla y se reintenta,
- **Entonces** ambos quedan registrados con canal, destinatario, resultado, fecha y reintentos, sin duplicar la cotización enviada.
- **Cubre:** RF-011, RNF-010, BR-020

**AC-025 (P2): Notificación al vendedor**
- **Dado** una cotización rechazada por el cliente,
- **Cuando** se registra el rechazo,
- **Entonces** el Vendedor recibe notificación por el canal configurado y el resultado queda registrado.
- **Cubre:** RF-028, BR-020

**AC-026 (P1): Restauración probada**
- **Dado** una prueba de recuperación con dataset y punto de restauración documentados,
- **Cuando** se simula pérdida de datos y se restaura el servicio,
- **Entonces** se mide pérdida temporal y tiempo de recuperación, se verifica consistencia de cotizaciones/PDF/auditoría y se reporta evidencia contra objetivos MVP RPO ≤24 h y RTO ≤8 h.
- **Cubre:** RF-029, RNF-005

**AC-027: Configuración del tenant**
- **Dado** un Administrador del Negocio,
- **Cuando** configura datos del negocio, logo/color, vigencia, prefijo, impuestos, descuentos, condiciones y conversión,
- **Entonces** se guardan y aplican a nuevas cotizaciones; COP, dos decimales y America/Bogota se mantienen como defaults fijos MVP y documentos existentes no cambian.
- **Cubre:** RF-001, BR-002, BR-010

**AC-028: Usuarios y tenants**
- **Dado** el Administrador de Plataforma y un nuevo negocio,
- **Cuando** crea tenant y primer Administrador, y este crea Vendedor,
- **Entonces** ambos se autentican con rol; el Vendedor solo ve sus cotizaciones y el Administrador ve/gestiona todas las del tenant.
- **Cubre:** RF-002, RNF-001, BR-001

**AC-029: Catálogo**
- **Dado** un concepto usado en una cotización enviada,
- **Cuando** se deshabilita,
- **Entonces** deja de ofrecerse en nuevos borradores pero sigue visible en el histórico y su precio no se recalcula.
- **Cubre:** RF-003, BR-003

**AC-030: Clientes**
- **Dado** dos clientes con la misma identificación en un tenant,
- **Cuando** se intenta registrar el segundo,
- **Entonces** se rechaza por unicidad; si se anula el primero, sigue visible en histórico.
- **Cubre:** RF-004, BR-014

**AC-031: Aislamiento entre tenants**
- **Dado** dos tenants con cotizaciones,
- **Cuando** un usuario intenta acceder a un recurso del otro tenant mediante identificador o token,
- **Entonces** el sistema responde que no existe y las pruebas automatizadas confirman que ninguna consulta filtra fuera del `tenant_id`.
- **Cubre:** RNF-001, BR-001

**AC-032: Rendimiento medible**
- **Dado** un entorno, dataset, mix de operaciones, concurrencia y duración de prueba definidos y registrados,
- **Cuando** se mide p95 en operaciones internas excluyendo proveedor externo/PDF y cálculo de cotización,
- **Entonces** se demuestra ≤500 ms para operaciones incluidas y ≤200 ms para cálculo, con reporte de métricas y errores.
- **Cubre:** RNF-002

**AC-033: Generación PDF y no duplicación**
- **Dado** una generación PDF normal y una que supera el objetivo de diez segundos o falla,
- **Cuando** se solicita el documento,
- **Entonces** el sistema devuelve PDF en el caso normal dentro del objetivo; en el lento/fallido informa error/estado y permite reintentar; no duplica número ni emisión y el documento coincide con snapshot. No se exige generación asíncrona en MVP.
- **Cubre:** RNF-003, RF-007, BR-021

**AC-034 (P1): Capacidad bajo carga**
- **Dado** escenario de carga con 20 usuarios concurrentes, dataset, duración y hardware documentados,
- **Cuando** se ejecuta la prueba,
- **Entonces** no hay pérdida/duplicación de operaciones críticas; se reportan error rate, latencia y recursos y se documentan limitaciones frente a RNF-002/RNF-004.
- **Cubre:** RNF-004, RNF-012

**AC-035: Internacionalización**
- **Dado** la interfaz, plantillas y notificaciones en español,
- **Cuando** se revisan los textos,
- **Entonces** todos provienen de claves externalizadas y permiten agregar otro idioma sin cambiar lógica.
- **Cubre:** RNF-006

**AC-036: Reglas de integración y seguridad específicas**
- **Dado** el despliegue,
- **Cuando** se revisa el manejo de tokens, secretos, datos personales y auditoría,
- **Entonces** se cumplen BR-013, RF-026, RF-027 y RF-029, con evidencia registrada.
- **Cubre:** RNF-007, RNF-008, RNF-009, RNF-010


**AC-037: Matriz de permisos**
- **Dado** usuarios de Plataforma, Administrador del Negocio y Vendedor en uno o más tenants,
- **Cuando** cada actor intenta las acciones de la matriz de permisos,
- **Entonces** solo se autorizan las acciones definidas; el acceso cruzado devuelve respuesta no reveladora; acciones privilegiadas quedan auditadas.
- **Cubre:** RF-002, RF-019, RF-021, RF-023, RNF-001

**AC-038: Validación de descuentos y valores**
- **Dado** cantidades cero/negativas, precios negativos, descuentos porcentuales >100 %, descuentos fijos superiores a base, descuento global superior a base, adicional negativo y valores límite,
- **Cuando** se calcula o finaliza,
- **Entonces** los valores inválidos se rechazan con error por campo, no hay total silenciosamente negativo ni cambios persistidos; valores válidos de cero y límite siguen las reglas aprobadas.
- **Cubre:** RF-005, RF-006, BR-004

**AC-039: Snapshot de configuración y documento**
- **Dado** una cotización emitida y cambios posteriores de catálogo, configuración, impuestos, condiciones o logo,
- **Cuando** se consulta o descarga documento histórico,
- **Entonces** conserva los valores y documento emitidos, no recalcula, y los cambios solo afectan cotizaciones nuevas.
- **Cubre:** RF-001, RF-003, RF-007, BR-002, BR-003

**AC-040 (P2): Fallos y reintentos de entrega automática**
- **Dado** un canal que falla, se recupera y recibe un retry/webhook duplicado,
- **Cuando** el sistema reintenta,
- **Entonces** registra todos los intentos, evita duplicar cotización/estado/eventos, no marca Enviada sin criterio de éxito y ofrece resultado accionable.
- **Cubre:** RF-011, RF-031, RNF-010, BR-020, BR-021

**AC-041 (P2): Telegram consentimiento y revocación**
- **Dado** un chat no vinculado, vinculado con consentimiento, o consentimiento revocado,
- **Cuando** se intenta enviar,
- **Entonces** solo se envía al chat iniciado y vinculado con consentimiento vigente; revocar bloquea futuros envíos; la vinculación es verificable y no expone chat_id públicamente.
- **Cubre:** RF-010, RF-011, BR-012

**AC-042 (P2): Notificaciones configurables**
- **Dado** eventos y preferencias configuradas por tenant/usuario,
- **Cuando** ocurre respuesta, vencimiento, fallo o PDF listo,
- **Entonces** se notifica solo a destinatarios/canales habilitados, registra estado y error, y un retry no duplica notificaciones.
- **Cubre:** RF-028, RF-030, RNF-010, BR-020, BR-021

**AC-043: Concurrencia e idempotencia**
- **Dado** solicitudes simultáneas para aceptar/versionar/anular/convertir y solicitudes duplicadas,
- **Cuando** se procesan,
- **Entonces** se aplica una sola transición válida, se crea máximo un pedido, no se duplican números ni eventos comerciales y las operaciones perdedoras reciben conflicto claro.
- **Cubre:** RF-015, RF-017, RF-021, BR-021

**AC-044 (P2): Reportes avanzados con definición de métricas**
- **Dado** cotizaciones de múltiples versiones y estados en distintos periodos,
- **Cuando** se consultan reportes de emitidas, aceptadas, rechazadas, vencidas, convertidas y valor,
- **Entonces** cada indicador usa la fecha y población definida, no duplica número base, y cotizaciones convertidas/pedidos se muestran en métricas separadas.
- **Cubre:** RF-022, BR-008, BR-010

**AC-045: Privacidad, revocación y supresión**
- **Dado** una solicitud de revocación de consentimiento o supresión/anonimización,
- **Cuando** se procesa,
- **Entonces** se registra solicitud y resultado, se elimina o anonimiza conforme a la política aprobada, se limita acceso a evidencia personal y se documenta tratamiento de respaldos y documentos retenidos.
- **Cubre:** RF-024, RF-027, RNF-009, BR-015

**AC-046: Pedido y transiciones**
- **Dado** pedidos Pendiente, EnProceso, Completado y Cancelado,
- **Cuando** se ejecutan transiciones permitidas y prohibidas,
- **Entonces** el historial registra actor/fecha/motivo, terminales no se reabren y pedido conserva snapshot/número.
- **Cubre:** RF-018, BR-016

## 13. Dependencias

- Generación y almacenamiento de PDF.
- Servicio de autenticación y recuperación de acceso.
- Enlace/token público, protección/rate limit básico.
- Proceso programado de vencimiento.
- Almacenamiento de documentos y respaldo.
- Revisión de política de privacidad/retención antes de producción.
- Telegram/email y proveedores de notificación son dependencias **posteriores**, no bloqueantes para el MVP del 03-12-2026.

La SPEC describe capacidades y resultados esperados; no prescribe framework, base de datos, arquitectura, proveedor, endpoints ni modelo de clases.

## 14. Restricciones y decisiones registradas

- Baseline inicial para Colombia; interfaz en español, moneda COP y zona horaria America/Bogota.
- Cada tenant usa una sola moneda en el MVP; no hay conversión monetaria.
- Un impuesto por línea/adicional; no hay retenciones.
- La aceptación es un registro de aceptación comercial, no firma digital certificada ni garantía de identidad.
- Compartición MVP por enlace/PDF manual; el envío se registra por confirmación del usuario, no por acuse técnico.
- Telegram, correo automático y API oficial de WhatsApp se posponen.
- Retención legal definitiva y procesos de supresión requieren revisión legal; no se presume cumplimiento por esta SPEC.
- Logo: formatos PNG/JPG; máximo 2 MB; SVG no se admite en MVP para reducir riesgos de sanitización.
- Administrador de Plataforma no tiene acceso ordinario al contenido comercial de tenant.
- Documento oficial no se modifica tras emisión; se genera versión nueva.
- Esta SPEC no define arquitectura ni tecnología; Architecture Agent debe justificar decisiones técnicas y respetar los requisitos funcionales.

## 15. Fuera de alcance de la entrega del 03-12-2026

- Telegram y correo automático; API oficial de WhatsApp y canales adicionales.
- Centro de notificaciones configurable, reglas avanzadas, colas/reintentos de proveedor.
- Analítica avanzada, dashboards de ventas, exportación CSV y reportes configurables.
- Detección avanzada de bots y evidencia forense de vistas.
- Facturación electrónica, pagos, conciliación y contabilidad.
- Inventario, despacho, logística y automatización operativa de pedidos.
- Firma digital certificada, CRM completo, campañas de marketing.
- Multi-moneda y conversión de tasas.
- Eliminación automática por retención, anonimización avanzada y portal de derechos.
- Integraciones no indicadas en el baseline.

## 16. Decisiones de producto y validaciones restantes

Las decisiones de producto se adoptaron como **baseline delegado y ratificado por la Product Owner el 23-11-2026**. La SPEC queda congelada (`FROZEN`); cualquier modificación posterior requiere solicitud, análisis de impacto y aprobación explícita. Las validaciones que permanecen son principalmente de arquitectura, ejecución, pruebas y revisión legal; no deben bloquear el plan salvo que revelen riesgo material.

### 16.1 Decisiones adoptadas para el baseline

| ID | Decisión | Estado / razón |
|---|---|---|
| DEC-001 | Multi-tenant con aislamiento estricto por tenant | Baseline; objetivo central del producto |
| DEC-002 | COP, 2 decimales, español, America/Bogota; una moneda por tenant | Baseline Colombia; simplifica MVP |
| DEC-003 | Vigencia por defecto 15 días calendario; hasta 23:59:59 local | Baseline comercial simple y configurable para nuevas cotizaciones |
| DEC-004 | Cliente: nombre obligatorio; identificación/contacto/dirección opcionales; identificación única si se informa | Reduce fricción de cotización |
| DEC-005 | Descuentos de línea y global solo con porcentajes configurados por el administrador; el global se aplica al subtotal después de descuentos de línea y excluye adicionales | Control comercial y cálculo verificable |
| DEC-006 | Un impuesto por línea/adicional; adicionales gravados/no gravados; no retenciones | Alcance calculable y acotado |
| DEC-007 | HALF_UP a 2 decimales; residuo de prorrateo a línea de mayor base; empate por orden visible | Resultado determinista |
| DEC-008 | Número base se asigna al emitir, no al guardar borrador; no reutilizar números emitidos | Evita consecutivos consumidos por borradores abandonados |
| DEC-009 | Emisión PDF oficial y compartir son eventos diferenciados: Emitida y Enviada; usuario registra compartición manual | No se requiere proveedor externo para MVP; evita afirmar delivery verificado |
| DEC-010 | Enlace público permite lectura y respuestas aceptar/rechazar/ajuste; respuesta solo dentro de vigencia | Flujo cliente útil sin cuenta |
| DEC-011 | Token: 256-bit mínimo, hash, rate limit; acciones hasta vencimiento; lectura hasta 30 días posterior; revocar al anular/reemplazar | Seguridad y UX con límites claros |
| DEC-012 | Admin negocio ve/gestiona todas las cotizaciones del tenant; vendedor solo las propias | RBAC sencillo y testeable |
| DEC-013 | Admin de Plataforma crea/activa tenant, no ve datos comerciales por defecto | Minimización de privilegios |
| DEC-014 | Versionar desde Enviada, Vista, Rechazada, Vencida o AjusteSolicitado; no desde Emitida, Aceptada, Convertida, Anulada o Reemplazada | Evita alterar cotizaciones aceptadas |
| DEC-015 | La versión previa se reemplaza solo al emitir nueva versión; no al crear borrador | Evita pérdida de versión vigente por abandono |
| DEC-016 | Pedido básico con estados Pendiente, EnProceso, Completado, Cancelado; sin inventario ni factura | Conversión demostrable con alcance reducido |
| DEC-017 | Reportes MVP: filtros/listado y conteos simples; pedidos se cuentan aparte | No duplicar valores ni crear analítica compleja |
| DEC-018 | Telegram/email automático, exportación CSV, dashboard avanzado y notificaciones configurables P2 | Fuera del plazo; no bloquean MVP |
| DEC-019 | Retención: no automatizar supresión ni fijar plazo legal sin revisión; conservar históricos durante operación inicial | Evita decisión legal inventada |
| DEC-020 | No se exige disponibilidad de producción/SLA; objetivos de rendimiento/capacidad son pruebas de MVP | Entrega académica/desarrollo, no servicio productivo garantizado |

### 16.2 Validaciones que siguen pendientes, pero no son preguntas de producto abiertas

| ID | Validación | Responsable sugerido | Efecto |
|---|---|---|---|
| VAL-001 | Confirmar fórmula de impuestos/descuentos con casos numéricos y criterio contable aplicable | Usuaria/negocio | Revisar AC-001–003 antes de implementar cálculo |
| VAL-002 | Definir tecnología, persistencia, PDF, autenticación, almacenamiento y despliegue | Architecture Agent | Decisión técnica, no de SPEC |
| VAL-003 | Ajustar dataset, carga y evidencia de pruebas al entorno real | Planning/QA | Documentar desviaciones |
| VAL-004 | Revisión de aviso de privacidad y tratamiento de datos personales antes de producción | Responsable del negocio/revisión jurídica | No afirmar cumplimiento legal |
| VAL-005 | Revisar disponibilidad del equipo y cortar P1 si amenaza P0 | Planning/usuaria | Mantener fecha objetivo |
| VAL-006 | Confirmar campos exactos y diseño de PDF con negocio | Usuaria/negocio | Usar plantilla simple si no hay feedback antes de planificación |

**Regla:** no se mantendrán OPEN-Q de producto que la usuaria haya delegado. Si aparece un dato nuevo que contradiga estas decisiones, se registra como cambio y se evalúa su impacto; no se cambia silenciosamente el baseline.

### 16.3 Estado de validaciones y decisiones

Las decisiones de producto delegadas están cerradas en DEC-001–020. No quedan preguntas abiertas de producto que bloqueen Architecture Agent o Planning Agent. Las validaciones VAL-001–006 se gestionan como tareas de revisión, arquitectura o ejecución; no autorizan a cambiar silenciosamente el baseline. Toda modificación se tramita mediante control de cambios y requiere aprobación explícita de la Product Owner.

## 17. Trazabilidad

La trazabilidad cubre RF/RNF, BR y AC. Los NEED/US de origen deben crearse por Planning/Product durante el levantamiento, sin inventar una fuente que no haya sido expresada. Para esta versión, el origen general es el objetivo de digitalizar y controlar el ciclo comercial de cotización; cada RF deriva de ese alcance y de decisiones DEC registradas.

| ID | Requisito/Regla | AC vinculados | Origen/decisión |
|---|---|---|---|
| RF-001 | Configuración tenant | AC-027, AC-039 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-002 | Usuarios y tenants | AC-028, AC-037 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-003 | Catálogo | AC-029, AC-039 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-004 | Clientes | AC-030 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-005 | Constructor | AC-003, AC-038 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-006 | Cálculo | AC-001, AC-002, AC-003, AC-038 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-007 | Vista previa/PDF | AC-004, AC-033, AC-039 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-008 | Numeración | AC-004, AC-005 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-009 | Enlace | AC-020 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-010 | Telegram | AC-023, AC-041 (P2) | NEED-BASELINE: ciclo de cotización / DEC |
| RF-011 | Entrega por canales | AC-024, AC-040, AC-041 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-012 | Vista | AC-007 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-013 | Respuesta portal | AC-008, AC-006 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-014 | Respuesta manual | AC-009, AC-006 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-015 | Versionado | AC-010, AC-006, AC-043 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-016 | Vencimiento | AC-011, AC-006 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-017 | Conversión | AC-012, AC-043 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-018 | Pedido | AC-013, AC-046 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-019 | Consulta | AC-014, AC-037 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-020 | Duplicado | AC-015 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-021 | Anulación | AC-016, AC-037, AC-043 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-022 | Reportes | AC-017, AC-044 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-023 | Auditoría | AC-018, AC-037 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-024 | Retención/eliminación | AC-019 (baja lógica), AC-045 (P2) | NEED-BASELINE: ciclo de cotización / DEC |
| RF-025 | Token | AC-020 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-026 | Seguridad | AC-021, AC-037 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-027 | Privacidad | AC-022 (revisión), AC-045 (P2) | NEED-BASELINE: ciclo de cotización / DEC |
| RF-028 | Notificaciones | AC-025, AC-042 (P2) | NEED-BASELINE: ciclo de cotización / DEC |
| RF-029 | Respaldo | AC-026 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-030 | Configuración notificaciones | AC-042 (P2) | NEED-BASELINE: ciclo de cotización / DEC |
| RF-031 | Estado entrega | AC-024, AC-033, AC-040 | NEED-BASELINE: ciclo de cotización / DEC |
| RF-032 | Exportación | AC-044 (P2) | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-001 | Aislamiento | AC-028, AC-031, AC-037 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-002 | Rendimiento | AC-032 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-003 | PDF | AC-033 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-004 | Capacidad | AC-034 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-005 | Recuperación | AC-026 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-006 | i18n | AC-035 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-007 | Token | AC-020 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-008 | Auditabilidad | AC-018, AC-036 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-009 | Privacidad | AC-019, AC-022, AC-045 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-010 | Integraciones | AC-024, AC-040, AC-042 | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-011 | Usabilidad/accesibilidad | AC-035 (ampliar) | NEED-BASELINE: ciclo de cotización / DEC |
| RNF-012 | Consistencia/idempotencia | AC-040, AC-043 | NEED-BASELINE: ciclo de cotización / DEC |
| BR-001–BR-022 | Reglas de negocio | AC-001–AC-046 según cobertura anterior | NEED/decisión por confirmar |

**Pendiente para la siguiente etapa:** asignar NEED/USER-STORY IDs, fuente/origen y aprobación; Planning Agent debe relacionar tareas con RF/AC y QA con tests/evidencias sin romper esta trazabilidad.

## 18. Historial de cambios

| Versión | Fecha | Cambio | Impacto | Estado/Aprobador |
|---|---|---|---|
| v0.1 | 2026-11-23 | Documento inicial | Base | En revisión; aprobación no demostrada |
| v0.2 | 2026-11-23 | Revisión técnica: gobernanza, permisos, estados, emisión/entrega, cálculo, concurrencia, reportes, privacidad, priorización, criterios y preguntas abiertas | Aclara contradicciones y prepara revisión humana | IN_REVIEW; sin aprobación |
| v0.3 | 2026-11-23 | Baseline de producto delegado, ratificado y congelado: cierre de decisiones, recorte P0/P1/P2 para entrega 03-12-2026, emisión/entrega, numeración, COP/Bogotá, vigencia, descuentos/impuestos, permisos y canales automáticos pospuestos | Reduce incertidumbre y scope para Planning/Architecture | FROZEN; ratificado por Product Owner |
| v0.4 | 2026-12-02 | Solicitud posterior: solo vendedores registran clientes y crean cotizaciones iniciales; el administrador configura presets porcentuales de descuento que el vendedor puede elegir | Alinea permisos y descuentos con la operación acordada | Aprobado en esta conversación |

## 19. Supuestos y decisiones de baseline

- Entrega objetivo jueves 3 de diciembre de 2026.
- Producto inicialmente dirigido a negocios colombianos; moneda COP, formato local y zona horaria Bogotá.
- MVP prioriza flujo completo de cotización antes que canales automáticos, analítica avanzada o personalización.
- Cliente puede consultar y responder mediante enlace sin crear cuenta.
- Compartición manual se registra como acción del usuario y no se presenta como confirmación del proveedor.
- Aceptación no es firma digital certificada.
- Los objetivos RNF son criterios de prueba para el MVP y deben documentarse; no constituyen SLA.
- Revisión legal de privacidad/retención se requiere antes de producción y no se resuelve por inferencia del agente.

## 20. Riesgos

| Riesgo | Impacto | Mitigación / requisito |
|---|---|---|
| Reglas económicas ambiguas o cálculo erróneo | Cotizaciones incorrectas | BR-004, AC-001/002/038; validación de negocio y pruebas de casos límite |
| Versiones inconsistentes / doble conteo | Reportes y respuestas incorrectos | BR-008/010/018, AC-010/044 |
| Falsos positivos de Vista | Indicador engañoso | BR-005, AC-007; etiquetar aproximado |
| Token/link abusado | Exposición de datos | RF-025, BR-013, AC-020; rate limit, expiración, revocación |
| Aislamiento de tenant defectuoso | Brecha de datos | RNF-001, AC-031/037; pruebas negativas de acceso |
| Dependencia de Telegram/proveedores | Fallos de entrega | Registro de canales, retry, link/PDF fallback y alcance opcional |
| Retención/supresión en conflicto | Incumplimiento o pérdida histórica | VAL-004; revisión legal, política y tratamiento de backups |
| Fallo o duplicación por concurrencia | Estados/pedidos inconsistentes | BR-021, RNF-012, AC-043 |
| PDF/logo malicioso o inválido | Seguridad/visualización | Restricciones, validación/sanitización y límites de archivo |
| Backups no cumplen RPO/RTO | Pérdida/indisponibilidad | RF-029, RNF-005, AC-026; restauración periódica probada |
| Scope demasiado amplio para MVP | Retrasos y sobrecarga | Priorización 3.2 y priorización P0/P1/P2 y seguimiento de fecha objetivo |
| Agente inventa decisiones | Requisitos falsos | Etiquetas de procedencia, preguntas abiertas, aprobación humana; guía de Specification Agent |

## 21. Glosario

- **Tenant:** negocio independiente dentro de la plataforma.
- **Versión activa:** versión más reciente emitida de un número base que no esté Reemplazada o Anulada; si está Vencida o Rechazada, no puede aceptarse.
- **PDF oficial:** documento inmutable generado durante la emisión.
- **Vista previa:** representación no oficial antes de emitir; no constituye documento emitido.
- **Snapshot:** copia congelada de reglas, líneas, impuestos y totales de una cotización.
- **Canal:** medio por el que se entrega o notifica una cotización.
- **Emitida:** cotización cuyo PDF oficial, número, snapshot y vigencia fueron creados, pero aún no se registra compartición.
- **Enviada:** cotización Emitida cuya compartición fue confirmada y registrada por el usuario.
- **Emisión:** generación del documento oficial, snapshot, número y vigencia; no implica que el cliente haya recibido o abierto el documento.
- **Compartición registrada:** confirmación del usuario de que compartió enlace/PDF; no equivale a entrega verificada ni apertura.
- **Versión:** revisión vinculada a un número base comercial; cada versión conserva historial y documento.
- **Idempotencia:** repetir la misma operación no crea efectos comerciales duplicados.

## 22. Registro de congelamiento y control de cambios

- [ ] Objetivo, alcance P0 y fecha objetivo aprobados por la usuaria.
- [ ] Baseline delegado y decisiones DEC-001–020 revisados; cambios registrados.
- [ ] RBAC y aislamiento multi-tenant verificados.
- [ ] Máquina de estados sincronizada con RF, BR, flujos, casos límite y AC.
- [ ] Emisión, PDF, número, vigencia, compartir y registro de envío definidos.
- [ ] Cálculo probado con ejemplos, límites y redondeo.
- [ ] Versionado, reemplazo, rechazo, vencimiento, anulación y conversión definidos.
- [ ] Pedido básico y reportes MVP acotados.
- [ ] Seguridad, tokens, datos personales y privacidad con requisitos explícitos; revisión legal pendiente separada.
- [ ] RNF medibles para entorno MVP, y evidencia de prueba planificada.
- [ ] Cada requisito P0 tiene AC asociado y cada AC tiene requisito/regla origen.
- [ ] P1/P2 identificados para que Planning Agent no los convierta en entregables obligatorios.
- [ ] No quedan contradicciones críticas; Architecture Agent recibe la SPEC con decisiones de negocio cerradas y decisiones técnicas por resolver.

### Ratificación del freeze

- **Estado:** `FROZEN`
- **Versión congelada:** `v0.3`
- **Fecha:** 23-11-2026
- **Ratificación:** confirmada por la Product Owner en conversación.
- **Alcance:** decisiones de producto, requisitos, reglas de negocio, prioridades P0/P1/P2 y criterios de aceptación de esta SPEC.
- **Pendientes:** validaciones VAL-001–006 siguen siendo tareas; no invalidan el freeze mientras no obliguen a cambiar el baseline.

### Control de cambios posterior al freeze

1. Architecture, Planning, Development y QA deben tratar esta versión como fuente normativa.
2. No cambiar requisitos, reglas, prioridades, criterios de aceptación ni alcance por iniciativa propia.
3. Si se detecta contradicción, imposibilidad técnica, riesgo de seguridad/legal o dependencia que afecte el baseline, registrar una **Change Request (CR)** con: motivo, evidencia, requisitos afectados, impacto en arquitectura/plazo/costo/riesgo, alternativas y recomendación.
4. La Product Owner decide aprobar o rechazar la CR. Una CR aprobada genera nueva versión de SPEC, actualiza trazabilidad y deja esta versión archivada como baseline anterior.
5. Las decisiones técnicas de arquitectura pueden resolverse sin modificar la SPEC, siempre que respeten sus requisitos y no cambien el comportamiento/alcance de producto.

**Confirmación:** `SPEC-001 v0.3` está congelada y lista para Architecture Agent.

---
document_id: IMPL-GUIDE-001
titulo: Guías de implementación de Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
architecture_ref: ARCH-001
version: 1.0
estado: PROPOSED
---

# Guías de implementación — Cotización Express

## 1. Propósito

Este documento traduce las decisiones de `ARCH-001` en reglas concretas para el equipo de implementación. No sustituye al plan de tareas ni cambia la SPEC.

## 2. Estructura de proyecto esperada

```text
app/
  main.py
  api/
    v1/
      auth.py
      platform.py
      tenant.py
      catalog.py
      customers.py
      quotes.py
      sharing.py
      orders.py
      reports.py
    public/
      quotes.py
    deps.py
    errors.py
  application/
    auth_service.py
    tenant_service.py
    quote_service.py
    calculation_service.py
    issuing_service.py
    sharing_service.py
    public_link_service.py
    public_quote_service.py
    order_service.py
    audit_service.py
    report_service.py
  domain/
    money.py
    calculator.py
    state_machine.py
    quote.py
    token.py
    numbering.py
    ports.py
  infrastructure/
    db/
      base.py
      session.py
      models.py
      repositories.py
    pdf/
      reportlab_renderer.py
    security/
      password_hasher.py
      session_store.py
      rate_limiter.py
    logging.py
  settings.py
alembic/
  versions/
tests/
  unit/
  integration/
  security/
  pdf/
web/
  src/
docs/
  api/openapi.yaml
```

## 3. Reglas de capas

- `api` solo valida, llama casos de uso y formatea respuesta. Sin reglas de negocio.
- `application` orquesta una transacción por caso de uso. Puede usar repositorios y puertos.
- `domain` no importa FastAPI, SQLAlchemy ni ReportLab.
- `infrastructure` implementa puertos definidos en `domain`.
- Si una regla de negocio aparece en un router, moverla a `domain` antes de merge.

## 4. Configuración

Usar Pydantic Settings:

```python
class Settings(BaseSettings):
    db_path: str = "var/cotizacion_express.db"
    session_ttl_hours: int = 8
    public_base_url: str = "http://127.0.0.1:8000"
    secret_key: str
    csrf_secret: str
    argon2_time_cost: int = 2
    argon2_memory_cost: int = 65536
    argon2_parallelism: int = 2
    log_level: str = "INFO"
```

Ningún valor por defecto de producción para `secret_key` o `csrf_secret`. La app debe fallar en arranque si faltan.

## 5. Manejo de dinero y cálculo

### 5.1 Reglas obligatorias

- Nunca usar `float` para dinero.
- API recibe/devuelve strings; dominio usa `Decimal`.
- Persistencia usa enteros en centavos.
- Cuantización: `ROUND_HALF_UP`, 2 decimales en cada importe.
- Porcentajes: basis points; `"15.00"` → `1500`.
- Validaciones de entrada (BR-004): `quantity > 0`; precio unitario y adicionales ≥ 0; descuentos ≥ 0; descuento de línea porcentual 0–100 % o monto ≤ base; descuento global solo porcentual 0–100 %; máximo un impuesto por línea o adicional; sin retenciones; sin totales negativos.
- `valid_until` se interpreta siempre en `America/Bogota`: aceptar offsets, persistir UTC, responder con `-05:00` en horario estándar.
- El borrador conserva `unit`, `conditions`, `notes` y descuento global como datos mutables; `quote_snapshots` se congela solo al emitir.
- Orden de cálculo por línea:
  1. `base = unit_price * quantity`
  2. `line_discount = base * discount_rate` o `min(discount_amount, base)`
  3. `taxable_base = base - line_discount`
  4. `tax = taxable_base * tax_rate`
  5. `line_total = taxable_base + tax`
- Descuento global:
  1. `net_subtotal = sum(taxable_base)` de líneas, sin adicionales.
  2. `global_discount = net_subtotal * global_rate`; si `net_subtotal = 0`, `global_rate` debe ser 0; de lo contrario, rechazar.
  3. Prorratear entre líneas con `taxable_base > 0` según `taxable_base / net_subtotal`.
  4. Asignar el residuo de centavo a la línea de mayor base; empate por orden de visualización.
  5. Recalcular impuestos con la base ya prorrateada.
  6. `sum(line_total) + sum(additional_total) == total` exactamente.
- Adicionales (BR-017): se suman después del descuento global; si son gravados, `additional_tax = amount * tax_rate`; si no, aportan solo su monto.

### 5.2 Contrato del calculador

```python
def calculate(snapshot_input: QuoteCalculationInput) -> QuoteCalculationResult:
    ...
```

`QuoteCalculationResult` incluye `lines`, `additionals`, `totals` y `payload_json` canónico. No accede a DB.

### 5.3 Pruebas mínimas

- 200 líneas con descuento global porcentual y residuo asignado a mayor base.
- Descuento global por monto → rechazo.
- Base neta cero con descuento global > 0 → rechazo.
- Descuento de línea por monto mayor a la base → rechazo.
- Porcentaje 100 % → base neta 0, impuestos 0, total igual a adicionales.
- Redondeo `.005` → `.01` por línea y por adicional.
- Adicional gravado y no gravado con un solo impuesto cada uno.
- Suma de líneas y adicionales igual al total en todos los casos.

## 6. Máquina de estados

```python
def assert_transition(current: QuoteState, target: QuoteState, actor: Actor) -> None:
    if target not in ALLOWED[current]:
        raise InvalidStateTransition(current, target)
```

Reglas:

- La transición se valida en dominio y se ejecuta dentro de la transacción del caso de uso.
- Estados: `BORRADOR|EMITIDA|ENVIADA|VISTA|ACEPTADA|RECHAZADA|AJUSTE_SOLICITADO|VENCIDA|REEMPLAZADA|ANULADA|CONVERTIDA`; no existe `PENDIENTE_ENVIO`.
- `ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO` pueden crear una nueva versión en `BORRADOR`; `CONVERTIDA`, `REEMPLAZADA`, `ANULADA` son terminales.
- Al compartir v2, la versión anterior solo pasa a `REEMPLAZADA` si está en `ENVIADA|VISTA|RECHAZADA|VENCIDA|AJUSTE_SOLICITADO`. Si está `ACEPTADA|CONVERTIDA`, se mantiene y se registra `replacement_skipped_reason`.
- Toda transición escribe `state_events` y `audit_logs` con el mismo `correlation_id`.
- UI no decide transiciones; solo envía intención (`issue`, `share`, `respond`, `cancel`, `duplicate`, `convert`).
- CR-001: usar regla dominante `ENVIADA` → reemplazo de versión anterior hasta decisión de PO.

## 7. Transacciones e idempotencia

- Un caso de uso = una `UnitOfWork`. No anidar sesiones.
- Para emisión y compartir, usar `BEGIN IMMEDIATE` explícito en SQLite.
- `IdempotencyService` usa `idempotency_records(scope, idempotency_key)` con clave persistida como hash.
- Si existe respuesta previa, devolverla sin re-ejecutar efectos.
- Si la ejecución falla, no guardar respuesta cacheada.
- `response_json` se filtra antes de persistir: prohibido `password`, `token`, `token_url`, `session`, `csrf`, `authorization`.
- API-033 y API-048 no usan idempotencia: emiten secretos de un solo uso.
- Tiempo de retención de idempotencia: 24 h.

Orden recomendado para emisión:

1. Validar permiso/estado/`If-Match`.
2. Verificar idempotencia.
3. Iniciar transacción inmediata.
4. Incrementar secuencia.
5. Construir snapshot con número.
6. Renderizar PDF.
7. Insertar versión, snapshot, líneas, documento, eventos.
8. Guardar respuesta de idempotencia.
9. Commit.
10. Devolver respuesta.

## 8. Repositorios y multi-tenancy

- Firma base: `get(tenant_id: str, entity_id: str)`, `list(tenant_id: str, filters: dict)`.
- Prohibido `session.query(Model).get(id)` sin `tenant_id`.
- Los modelos SQLAlchemy deben tener `tenant_id` con `index=True`.
- Catálogo expone `reference`, `unit` y `default_tax_id`; la API de cotización toma `unit` y `tax_rate` como valores por defecto editables.
- FK compuesta cuando el padre también tiene `tenant_id`.
- Prueba de humo por cada repositorio: crear entidad en tenant A e intentar leer desde tenant B.

## 9. Seguridad en código

- Contraseñas: `PasswordHasher.hash()` / `verify()` usando Argon2id; nunca `hashlib.sha256(password)`.
- Tokens opacos: `secrets.token_bytes(32)`; hash con `hashlib.sha256(token.encode()).hexdigest()`.
- Comparación de hashes: `hmac.compare_digest`.
- Cookies configuradas en el response, nunca en localStorage.
- CSRF middleware valida `X-CSRF-Token` para `POST/PATCH/DELETE` internos.
- Sanitizar logs con filtro de claves sensibles antes de emitir.
- Configurar redacción de rutas en proxy y Uvicorn access logs para `/c/{token}` y `/public/v1/quotes/{token}`; `logging.yaml` y `nginx.conf` son parte del entregable.
- En errores públicos, usar siempre el mismo mensaje para token inválido/expirado/revocado.

## 10. PDF

- Renderizador implementa `PdfPort.render(snapshot: dict, settings: dict) -> bytes`.
- Plantilla `quote_v1.html`→ReportLab flowables con Helvetica.
- Validar logo antes de guardarlo: MIME permitido, ≤2 MB, dimensiones ≤2000 px.
- Si logo inválido, configuración rechazada con `422 field_errors.logo`.
- Incluir siempre: número, fecha, vigencia, cliente, vendedor, líneas, impuestos, total, condiciones, razón social/NIT, dirección, teléfono y correo de contacto del tenant.
- Guardar `sha256(pdf_bytes)` y `len(pdf_bytes)` en `quote_documents`.

## 11. Tokens públicos y rate limit

```python
def create_or_rotate_public_link(tenant_id, quote_version_id, valid_until, reason):
    revoke_current_enabled_token(tenant_id, quote_version_id)
    token = secrets.token_urlsafe(32)
    expires_read = valid_until + timedelta(days=30)
    save(token_hash=sha256(token), token_prefix=token[:4], state="DISABLED", rotation_reason=reason, ...)
    audit("TOKEN_CREATED" if first else "TOKEN_ROTATED", token_prefix=token[:4])
    return f"{settings.public_base_url}/c/{token}"
```

- API-033 devuelve la URL una sola vez, sin `Idempotency-Key`; la caché de idempotencia nunca la contiene.
- API-029 solo habilita el token vigente; no devuelve URL ni token.
- `expires_at_action = valid_until`; acceso de solo lectura hasta `expires_at_read = valid_until + 30 días`.
- Revocar tokens al anular, reemplazar o rotar versión, en la misma transacción.
- `RateLimiter` usa `public_token_attempts` para portal y `login_attempts` para login/forgot.
- No guardar IP completa; usar `/24`/`/48` o hash truncado.

## 12. Errores y respuestas

- Middleware convierte excepciones de dominio a `problem+json`.
- Mapa obligatorio:
  - `InvalidStateTransition` → 409.
  - `VersionConflict` → 412.
  - `CrossTenantAccess` → 404.
  - `TokenInvalid` → 404 neutral.
  - `RateLimitExceeded` → 429 + `Retry-After`.
- Nunca devolver stack traces en producción.
- Toda respuesta incluye `X-Correlation-Id`.

## 13. Migraciones

- Una revisión Alembic inicial con todo el esquema.
- Cada cambio posterior lleva mensaje descriptivo y prueba de up/down.
- No ejecutar `alembic upgrade` desde múltiples réplicas simultáneas.
- Antes de deploy: `alembic check` o revisión manual de modelos vs migraciones.

## 14. Pruebas

| Comando propuesto | Uso |
|---|---|
| `pytest tests/unit` | Dominio puro, rápido |
| `pytest tests/integration` | API + DB temporal |
| `pytest tests/security` | Cross-tenant, CSRF, tokens |
| `pytest tests/pdf` | PDF y hash |
| `pytest` | Suite completa en CI |

- DB de prueba: SQLite en archivo temporal con WAL; no `:memory:` para pruebas de concurrencia.
- Cada prueba crea su propio tenant y datos; sin estado global compartido.
- Nombres de prueba deben referenciar el AC cubierto: `test_ac010_previous_version_replaced`.

## 15. CI y calidad

Pipeline mínimo en GitHub Actions:

1. `python -m compileall app`.
2. `pytest`.
3. `alembic check` (cuando esté disponible).
4. Build del SPA (`npm --prefix web run build`).
5. Generar `docs/api/openapi.yaml` y verificar que no haya diff inesperado.

Opcional pero recomendado: `ruff check app tests` y `mypy app --ignore-missing-imports`.

## 16. Definition of Done

Una tarea se considera terminada cuando:

- Código con pruebas que referencian al AC correspondiente.
- Contrato OpenAPI actualizado si cambia API.
- Migración incluida si cambia modelo de datos.
- Sin secretos ni tokens en logs de aplicación, proxy ni Uvicorn.
- Trazabilidad actualizada en `ARCHITECTURE_TRACEABILITY.md` si cambia cobertura.
- Revisión de otro miembro o checklist de autorrevisión.
- No introduce funcionalidad P2.

## 17. Checklist de release P0

- [ ] Todas las AC P0 pasan.
- [ ] CR-001, CR-002, CR-003 y CR-004 resueltas o aceptadas con decisión registrada.
- [ ] Backup de prueba restaurado con éxito.
- [ ] HTTPS y headers configurados.
- [ ] Roles verificados con los 3 perfiles.
- [ ] Enlace público revocado al anular/reemplazar/rotar y URL entregada solo por API-033.
- [ ] API-029 no devuelve URL y respuestas idempotentes no contienen secretos.
- [ ] PDF descargable y con número correcto; preview no oficial sin número.
- [ ] Sin endpoints Telegram/email automático ni exportación CSV.
- [ ] Duplicado y anulación cubiertos por pruebas.
- [ ] Logs de aplicación, proxy y Uvicorn sin secretos.
- [ ] `valid_until` mostrado en `-05:00` y equivalente a 23:59:59 Bogotá.
- [ ] Auditoría consultable por Admin; alta/desactivación de tenant y reset manual probados.
- [ ] Documentación de operación entregada.

## 18. Prohibiciones explícitas

- No usar `float` para dinero.
- No guardar token completo ni devolverlo desde compartir, idempotencia o auditoría.
- No intentar reconstruir tokens desde hashes; ante pérdida, rotar.
- No mandar correo ni Telegram desde P0.
- No implementar exportación CSV en P0.
- No mutar versión emitida.
- No eliminar físicamente clientes/cotizaciones.
- No añadir dependencias externas sin ADR.
- No copiar reglas de la SPEC textualmente en la UI sin validación backend.
- No marcar una tarea como terminada sin prueba asociada.

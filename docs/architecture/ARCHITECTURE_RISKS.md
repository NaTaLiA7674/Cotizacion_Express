---
document_id: ARCH-RISKS-001
titulo: Riesgos de arquitectura de Cotización Express
spec_ref: SPEC-001 v0.3 FROZEN
architecture_ref: ARCH-001
version: 1.1
estado: PROPOSED
---

# Riesgos de arquitectura — Cotización Express

## 0. Changelog v1.1

- CR-012: Telegram mínimo entra en P0 operativo; se registran riesgos de bot único, secreto de webhook, deep links y callbacks.
- Cross-tenant se trata como `404`; rate limit público por bucket de IP.
- Correo automático, CSV, notificaciones configurables y supresión automatizada permanecen excluidos.

## 1. Escala de evaluación

- **Probabilidad**: Baja / Media / Alta.
- **Impacto**: Bajo / Medio / Alto.
- **Exposición**: `Probabilidad × Impacto` simplificada: B=1, M=2, A=3.
- Todo riesgo con exposición ≥ 4 tiene mitigación obligatoria y responsable.

## 2. Registro de riesgos

| ID | Riesgo | Prob. | Impacto | Exp. | Mitigación | Responsable | Disparador |
|---|---|---|---|---|---|---|---|
| RISK-001 | Contradicción CR-001 sobre cuándo reemplazar versión vigente | Alta | Alto | 9 | Aplicar regla dominante `ENVIADA`; decidir CR antes de cerrar plan | Product Owner + Arquitecto | Revisión de DEC-015 vs RF-015/BR-008/BR-018 |
| RISK-002 | RNF-002 y AC-032 tienen objetivos de latencia distintos | Alta | Medio | 6 | Diseñar para 500 ms/200 ms; CR-002 | Arquitecto | Medición en staging |
| RISK-003 | Ventana de lectura pública ambigua (24 h vs 30 días) | Alta | Medio | 6 | Aplicar BR-013/DEC-011; CR-003 | Product Owner | Prueba `test_read_window` |
| RISK-004 | Filtro de bots insuficiente para AC-007 | Media | Medio | 4 | Filtrar UA conocidos; no guardar IP/UA; CR-004 | Backend + PO | Revisión de vistas |
| RISK-005 | SQLite con escrituras concurrentes | Media | Alto | 6 | WAL, `BEGIN IMMEDIATE`, transacciones cortas, `busy_timeout` | Backend | Errores `database is locked` |
| RISK-006 | Número quemado si falla PDF | Baja | Alto | 3 | Render dentro de la transacción; rollback completo | Backend | `test_issue_failure_no_number` |
| RISK-007 | Fuga de token por logs/referrer | Media | Alto | 6 | Hash, `no-referrer`, filtro de aplicación + redacción en proxy/Uvicorn, headers | Seguridad | Revisión de logs |
| RISK-008 | Cross-tenant por código nuevo | Media | Alto | 6 | Repos sin `get(id)` global, FK compuesta, tests por repositorio | Backend | PR sin prueba de tenant |
| RISK-009 | PDF con plantilla incorrecta o logo inválido | Media | Medio | 4 | Validación MIME/tamaño, Helvetica, tests de contenido | Backend/QA | Revisión de PDF |
| RISK-010 | Alcance P1/P2 se filtre a P0 | Media | Medio | 4 | Checklist de release, banderas de módulo, revisión de PR | Tech Lead | Endpoint no previsto |
| RISK-011 | No hay evidencia empírica de rendimiento | Alta | Medio | 6 | Plan de medición en staging; no afirmar hasta ejecutar | QA | Reporte de latency |
| RISK-012 | Backup no restaurado correctamente | Media | Alto | 6 | Procedimiento de restore y prueba antes de entrega | Operación | Simulacro de restore |
| RISK-013 | Ratificación legal pendiente interpretada como cumplimiento | Media | Medio | 4 | Lenguaje técnico, no legal; registrar estado en docs | PO | Revisión de documentación |
| RISK-014 | Dependencia de Python/FastAPI sin experiencia del equipo | Media | Medio | 4 | Spike inicial, plantilla de proyecto, pair review | Tech Lead | Primer sprint |
| RISK-015 | Frontend y backend divergen en contratos | Media | Medio | 4 | OpenAPI como fuente, generación de tipos, tests de contrato | Frontend/Backend | Diff de OpenAPI |
| RISK-016 | Migración futura a PostgreSQL costosa | Baja | Medio | 2 | SQLAlchemy + evitar SQL específico salvo `BEGIN IMMEDIATE` aislado | Arquitecto | Cambio de motor |
| RISK-017 | Pérdida de auditoría por logs rotados | Baja | Medio | 2 | `audit_logs` en DB además de logs de stdout | Backend | Revisión de retención |
| RISK-018 | Idempotencia mal implementada genera duplicados | Media | Alto | 6 | `idempotency_records`, respuesta filtrada sin secretos, 24 h, pruebas de reintento | Backend | Doble POST |
| RISK-019 | Pérdida del enlace público sin posibilidad de recuperarlo | Media | Medio | 4 | API-033 rota con auditoría; UI avisa de un solo uso; hash-only imposibilita reconstrucción | Backend/Frontend | Usuario reporta enlace perdido |
| RISK-020 | Login ambiguo por email duplicado entre tenants | Media | Alto | 6 | `UNIQUE(email)` global y API-001 sin campo tenant | Backend | Dos usuarios con mismo email |
| RISK-021 | Campos de SPEC sin persistencia (unidad, condiciones, dirección, motivo) | Media | Medio | 4 | Columnas agregadas al modelo y snapshot; checklist de release | Backend/QA | PDF o API sin dato esperado |

## 3. Change Requests como riesgos de producto

| CR | Conflicto | Riesgo si no se resuelve | Decisión provisional | Acción requerida |
|---|---|---|---|---|
| CR-001 | DEC-015 vs RF-015/BR-008/BR-018/AC-010 | Estado incorrecto y pruebas contradictorias | Reemplazo al pasar a `ENVIADA` | PO confirma y ajusta DEC-015 |
| CR-002 | RNF-002 vs AC-032 | Criterio de aceptación ambiguo | Objetivo 500 ms / 200 ms | PO alinea RNF-002 con AC-032 |
| CR-003 | RF-025 (24 h) vs BR-013/DEC-011 (30 días) | Enlaces cerrados antes de tiempo | 30 días lectura, acciones hasta vencimiento | PO confirma BR-013 |
| CR-004 | AC-007 en P0 (`AC-001`–`012`) y en P1 | Prioridad y alcance ambiguos | Vista básica implementada, sin bloquear P0 | PO confirma clasificación definitiva |
| CR-012 | `PLAN-001 v0.4` eleva Telegram a P0 vs SPEC/ARCH v1.0 P2 | Alcance contradicho y dependencia no prevista | Telegram mínimo operativo, SPEC congelada, bot de plataforma | PO confirma formalmente la decisión |

Estos CR no se resolvieron cambiando `docs/spec.md`. La arquitectura es explícita sobre la regla provisional usada.

## 4. Riesgos técnicos por decisión

| Decisión | Riesgo asociado | Contingencia |
|---|---|---|
| Monolito modular | Crecimiento desordenado de módulos | Reglas de capas y ADR de extracción futura |
| SQLite | Límite de escritura concurrente | Migrar a PostgreSQL conservando repositorios |
| Sesiones opacas | Tabla de sesiones crece | Job de limpieza de expiradas; TTL 8 h |
| PDF en BLOB | Crecimiento de DB | Compresión, políticas de retención y exportación futura |
| Decimal/centavos | Errores de conversión en API | Validación Pydantic de string decimal y tests de redondeo |
| Token en URL | Fuga por copia/pega o pérdida | URL solo en API-033, expiración, revocación/rotación, rate limit, no-referrer |
| Bot de plataforma compartido | Vinculación cross-tenant o mensaje a interlocutor ajeno | `chat_id` por tenant, deep link de un solo uso y 404 cross-tenant |
| Secreto de webhook | Suplantación del bot | Header `X-Telegram-Bot-Api-Secret-Token`, comparación constante, modo webhook opcional |
| Deep link y callback | Reuso, vencimiento o respuesta duplicada | Hash de código, 24 h, un solo uso, `telegram_pending_inputs` de 10 min y `PublicQuoteService.respond` |

## 5. Mitigaciones prioritarias antes del primer sprint

1. Cerrar CR-001..CR-004 y CR-012 con el Product Owner.
2. Crear plantilla de proyecto con FastAPI + Alembic + pytest y un healthcheck verde.
3. Implementar `Money` y `Calculator` con pruebas de redondeo antes de cualquier endpoint.
4. Implementar `TenantContext` y prueba cross-tenant antes de crear clientes/cotizaciones.
5. Implementar emisión transaccional con PDF simulado, luego sustituir por ReportLab.
6. Definir procedimiento de backup/restore y ejecutar simulacro.
7. Verificar en CI que API-029/idempotencia no devuelven URL, que API-033 rota con auditoría y que access logs redactan tokens.
8. Verificar `valid_until` en `-05:00`, `REEMPLAZADA` con guardia y campos de SPEC persistidos en snapshot.

## 6. Riesgos asumidos

- No se implementa alta disponibilidad ni balanceo.
- No se ofrece SLA de respuesta en picos fuera de la carga especificada.
- No se implementan pruebas de carga exhaustivas; solo medición objetivo en staging.
- No se implementa detección avanzada de bots (P2).
- No se declara cumplimiento legal sin ratificación.

## 7. Señales de alerta

- Aparece `database is locked` en pruebas de integración → revisar transacciones.
- Un AC P2 aparece en un PR → rechazar y documentar, salvo Telegram mínimo cubierto por CR-012.
- Un token aparece en logs → rotar/revocar y corregir filtro.
- Un cambio de estado no genera `state_events` → bloquear merge.
- La latitud de medición supera 500 ms → optimizar consultas antes de ampliar alcance.

## 8. Aceptación

Este registro se considera suficiente para Planning cuando cada riesgo con exposición ≥ 4 tiene una tarea explícita en `docs/plan.md` o una decisión registrada del Product Owner.

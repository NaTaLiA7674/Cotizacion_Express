# Cambios del plan · PLAN-001

- **De:** PLAN-001 v0.1 PROPOSED
- **A:** PLAN-001 v0.2 PROPOSED
- **Fecha:** 2026-11-27
- **SPEC:** SPEC-001 v0.3 FROZEN
- **Arquitectura:** ARCH-001 v1.0 PROPOSED
- **Estado de los CR propuestos:** borradores, **no aplicados**.

## 1. Registro de cambios

| ID cambio | Sección afectada | Cambio | Razón |
|---|---|---|---|
| CHG-001 | Resumen y cronograma | Capacidad recalculada desde `2026-11-27`; 30 h brutas, 22.5 h ejecutables, 4.5 h buffer, 3 h demo | v0.1 usaba `23-nov` y 66 h sin respetar sábado/demo |
| CHG-002 | Cronograma | Días `27`, `28`, `29-nov` corregidos; `28-nov` = 3 h, `29-nov` = 0 h | Error aritmético y trabajo dominical inexistente |
| CHG-003 | `tools/check_plan.py` | Script nuevo que valida horas por día, total, buffer y dependencias | v0.1 no tenía comprobación automática |
| CHG-004 | Escenarios CAP-001 | Tres escenarios A/B/C con cuenta de horas; recomendación C | “Aceptar riesgo” no era una decisión |
| CHG-005 | Backlog | Rangos optimista/probable y base de estimación para las 45 tareas | Era necesario mostrar suma del caso probable |
| CHG-006 | Backend | `TASK-007`, `018`, `019`, `026`, `027`, `036` con rango y base explícitos | Tareas de mayor incertidumbre |
| CHG-007 | Frontend | `TASK-030` 8 h, `TASK-031` 13 h, `TASK-032` 10 h probables; desglose por flujo | v0.1 reservaba ~7 h concentradas el `2-dic` |
| CHG-008 | Contratos | Code-first desde Pydantic; `docs/api/openapi.yaml` generado en `TASK-001/008/025` | Evita contratos duplicados sin perder entregable ni IDs |
| CHG-009 | Dependencias | `TASK-020`, `TASK-021`, `TASK-024` pasan después de `TASK-026` | Estaban programadas antes de su dependencia |
| CHG-010 | P1/P0 | `AC-035` → `TASK-033`; `AC-034` → `TASK-044`; `AC-036` → `TASK-045` | P1 consumía horas del baseline P0 |
| CHG-011 | Nuevas tareas | `TASK-041` CI, `TASK-042` seed 2 tenants, `TASK-043` staging temprano con redacción | Faltaban del plan v0.1 |
| CHG-012 | Rendimiento | `TASK-035` se ejecuta el `2-dic`, no el último día | `AC-032` P0 no podía quedar al final |
| CHG-013 | Último día | `3-dic` queda para demo/congelación/correcciones menores | v0.1 sobrecargaba el día de entrega |
| CHG-014 | Decisiones | CR/VAL vencidos marcados como vencidos con regla provisional y nueva fecha | No se pueden reprogramar silenciosamente |
| CHG-015 | Trazabilidad | AC→TASK→TEST actualizada; ningún AC P0 huérfano | conservar trazabilidad completa |
| CHG-016 | Reglas provisionales | `CR-001..CR-005` conservadas sin cambio de contenido | No se rehace lo ya acordado |
| CHG-017 | Exclusiones | P2 y endpoints fuera de `API-001`–`API-048` permanecen excluidos | Restricción de SPEC/arquitectura |
| CHG-018 | Arquitectura | Los seis pendientes de `TASK-004` se conservan | No se cambian decisiones de `ARCH-001` sin CR |

## 2. Borradores de CR para el escenario B

Estos CR son propuestas para si la Product Owner decide mantener el `3-dic` a toda costa. **Ninguno está aplicado** en `docs/plan.md` v0.2.

### CR-006: Postergar portal público, token y compartición

| Campo | Propuesta |
|---|---|
| Conflicto | `AC-007`, `AC-008`, `AC-020` son P0 pero consumen ~25.5 h probables con token, portal y compartir |
| Propuesta | Mover a P1 `API-029`, `API-033`–`API-043`, vista/respuesta pública y UI de compartir; la demo usa respuesta manual interna |
| AC P0 afectados | `AC-004`, `AC-006`, `AC-007`, `AC-008`, `AC-016`, `AC-020` |
| Ahorro estimado | ~25.5 h probables |
| Regla si no se decide | No se recorta; el portal queda reportado como no entregado |
| Deadline | `27-nov 18:00` |

### CR-007: Postergar emisión oficial y PDF ReportLab

| Campo | Propuesta |
|---|---|
| Conflicto | `AC-004`, `AC-033`, `AC-039` requieren transacción, número, snapshot y PDF en ~17 h probables |
| Propuesta | Entregar solo preview no oficial sin número ni BLOB; PDF oficial y numeración pasan a P1 |
| AC P0 afectados | `AC-004`, `AC-005`, `AC-033`, `AC-039` |
| Ahorro estimado | ~17 h probables |
| Regla si no se decide | Plantilla Helvetica simple según `VAL-006`, sin afirmar PDF oficial completo |
| Deadline | `27-nov 18:00` |

### CR-008: Reducir SPA a demo técnica

| Campo | Propuesta |
|---|---|
| Conflicto | SPA completa cuesta ~29.5 h probables y no entra antes del `3-dic` |
| Propuesta | Sustituir por Swagger generado desde OpenAPI y un formulario mínimo de cálculo; pantallas de admin, constructor, emisión y portal pasan a P1 |
| AC P0 afectados | `AC-001`, `AC-003`, `AC-004`, `AC-006`, `AC-007`, `AC-008`, `AC-020`, `AC-027`, `AC-028`, `AC-029`, `AC-030`, `AC-037`, `AC-038` |
| Ahorro estimado | ~29.5 h probables |
| Regla si no se decide | No se sustituye la UI por atajo; se reporta frontend no entregado |
| Deadline | `27-nov 18:00` |

### CR-009: Postergar ciclo operativo completo

| Campo | Propuesta |
|---|---|
| Conflicto | Clientes, catálogo, reglas de negocio, idempotencia, estados, respuestas, auditoría y despliegue suman ~67.5 h probables |
| Propuesta | Reducir la entrega a contrato + base técnica + `TenantContext` + cálculo unitario; el ciclo completo de cotización pasa a P1 |
| AC P0 afectados | `AC-001`, `AC-002`, `AC-003`, `AC-006`, `AC-009`, `AC-010`, `AC-011`, `AC-012`, `AC-013`, `AC-014`, `AC-015`, `AC-018`, `AC-019`, `AC-021`, `AC-025`, `AC-027`–`AC-032`, `AC-037`, `AC-038`, `AC-039`, `AC-043` |
| Ahorro estimado | ~67.5 h probables |
| Regla si no se decide | Mantener P0 y escalar hueco a PO; no se elimina alcance por defecto |
| Deadline | `27-nov 18:00` |

### CR-010: Reducir validación final de seguridad y autenticación

| Campo | Propuesta |
|---|---|
| Conflicto | Login y suite completa de seguridad/juicio final consumen ~8.5 h probables y están al final del camino crítico |
| Propuesta | Demo con credenciales sembradas y checklist reducido; la suite completa de `SECURITY_DESIGN.md:234` pasa a P1 |
| AC P0 afectados | `AC-021`, `AC-028`, `AC-031`, `AC-037`, `AC-043` |
| Ahorro estimado | ~8.5 h probables |
| Regla si no se decide | No se elimina ninguna prueba de seguridad obligatoria |
| Deadline | `27-nov 18:00` |

## 3. Cuenta agregada del escenario B

| Concepto | Horas probables |
|---|---:|
| P0 completo | 164.5 |
| Ahorro CR-006 | 25.5 |
| Ahorro CR-007 | 17.0 |
| Ahorro CR-008 | 29.5 |
| Ahorro CR-009 | 67.5 |
| Ahorro CR-010 | 8.5 |
| Ahorro total estimado | 148.0 |
| P0 resultante | 16.5 |
| Capacidad ejecutable disponible | 22.5 |
| Holgura resultante | 6.0 |

La cuenta es indicativa: los CR se traslapan en tareas parciales y deben recalcularse con el backlog oficial si PO aprueba cualquiera de ellos. El escenario B conserva como mínimo `TASK-001`, `002`, `003`, `004`, `005`, `008`, `009`, `041`, `042` por 21.5 h probables; la tabla anterior muestra que el recorte es quirúrgico solo si se aplican todos los CR y se revisa la doble contabilidad.

## 4. Decisión pendiente

- Recomendación del planning: **Escenario C (extender ≈28 días laborables)**.
- Si PO elige B: aprobar CR-006..CR-010 antes del `27-nov 18:00`, regenerar `docs/plan.md`, `docs/traceability.md` y ejecutar `tools/check_plan.py`.
- Si PO elige A: dejar constancia explícita de que P0 no es viable y no usar lenguaje de “entrega completa”.

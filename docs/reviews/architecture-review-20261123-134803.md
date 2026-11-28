## Evaluación contra la rúbrica (cita de IDs)

| # | Criterio de la rúbrica | Resultado | Evidencia (IDs) | Acción correctiva recomendada |
|---|------------------------|-----------|-----------------|------------------------------|
| 1 | **¿La arquitectura responde a la SPEC?** | **CUMPLE** | La arquitectura está referenciada a `SPEC-001` (ARCH‑001) y la tabla de trazabilidad (ARCH‑001 §16) enlaza cada requisito funcional (RF‑001…RF‑029) y no funcional (RNF‑001…RNF‑010) con drivers, ADR y componentes. | Mantener la tabla actualizada cuando se añadan o modifiquen requisitos. |
| 2 | **¿Los principales drivers están identificados y vienen de requisitos reales?** | **CUMPLE** | Drivers DRV‑001 a DRV‑010 (ARCH‑001 §1) citan explícitamente requisitos funcionales (RF‑xxx) y no funcionales (RNF‑xxx). | Ninguna. |
| 3 | **¿Se consideraron las restricciones?** | **CUMPLE** | Restricciones CON‑001, CON‑002, CON‑003 (ARCH‑001 §2) y su impacto en componentes (CMP‑001, CMP‑007, CMP‑009, etc.). | Ninguna. |
| 4 | **¿Se compararon al menos 3 alternativas?** | **CUMPLE** | Alternativas ALT‑001, ALT‑002, ALT‑003 (ARCH‑001 §4). | Ninguna. |
| 5 | **¿La decisión está justificada? ¿Los pesos de la matriz están justificados y no inventados para favorecer una opción?** | **PARCIAL** | Justificación de la decisión en ADR‑001 (se menciona “mantener la integridad… sin complejidad de transacciones distribuidas”). La matriz de decisión (ARCH‑001 §5) indica que los pesos provienen de “drivers críticos de la SPEC: Simplicidad 0.4 por modificabilidad y testabilidad (BR‑004)”. Sin embargo, **BR‑004** no aparece en el paquete y no se muestra evidencia cuantitativa (p.ej., análisis de coste‑beneficio, pruebas de carga). | 1) Incluir los Business Rules (BR‑xxx) referenciados y explicar su vínculo con los pesos. 2) Añadir datos empíricos o estimaciones (p.ej., story points, pruebas de rendimiento) que respalden la puntuación 5/2/4 asignada a cada alternativa. |
| 6 | **¿Los atributos de calidad influyeron realmente en la decisión?** | **CUMPLE** | Atributos de calidad (Modificabilidad, Testabilidad, Seguridad) en ARCH‑001 §3 y su operacionalización en la matriz (Simplitud, Aislamiento, Rendimiento). | Ninguna. |
| 7 | **¿Las responsabilidades están separadas? ¿Componentes y fronteras coherentes?** | **CUMPLE** | Componentes CMP‑001…CMP‑010 (ARCH‑001 §8) y la separación de capas (aplicación, dominio, infraestructura). El patrón Hexagonal se usa dentro del Quote Engine (CMP‑002). | Verificar que los límites de módulo no se violen en futuras extensiones (p.ej., al extraer CMP‑004). |
| 8 | **¿Cada patrón tiene un problema de diseño concreto?** | **CUMPLE** | Strategy (variabilidad de reglas de cálculo – BR‑004, BR‑017) y Repository (aislamiento de persistencia – RNF‑001, AC‑031) descritos en ARCH‑001 §12. | Ninguna. |
| 9 | **¿Riesgos y supuestos explícitos?** | **CUMPLE** | Riesgo RISK‑001 (fuga de datos entre tenants) y supuesto de base de datos PostgreSQL (ARCH‑001 §13‑14). | Definir plan de mitigación para RISK‑001 (p.ej., pruebas de filtro automático). |
|10| **¿Puede el equipo defenderla sin depender de la IA?** | **CUMPLE** | ADR‑001 y la matriz son documentos humanos; no aparecen recomendaciones “generadas por IA”. | Ninguna. |
|11| **¿Hay trazabilidad REQ → DRV → ADR → CMP?** | **CUMPLE** | Tabla de trazabilidad (ARCH‑001 §16) enlaza cada RF/RNF con driver, ADR‑001 y componentes. | Mantener la tabla sincronizada con cambios de requisitos. |
|12| **¿Se evita presentar recomendaciones de IA como decisiones humanas?** | **CUMPLE** | No se citan recomendaciones de IA; todas las decisiones están documentadas en ADR‑001 y la matriz. | Ninguna. |

---

## Preguntas de defensa (respuestas con evidencia)

| Pregunta | Respuesta | Evidencia |
|----------|-----------|-----------|
| **Qué requisito condicionó más** | RF‑007 (Generación de PDF y aviso) y RF‑004 (Auditabilidad) impulsaron los drivers DRV‑002, DRV‑006 y DRV‑004, que a su vez influyeron fuertemente en la elección del monolito modular por su simplicidad de gestión de transacciones y generación de snapshots. | DRV‑002, DRV‑006 (ARCH‑001 §1); ADR‑001 (drivers atendidos). |
| **Drivers principales** | DRV‑001 (aislamiento lógico), DRV‑003 (rendimiento), DRV‑004 (auditabilidad), DRV‑005 (disponibilidad), DRV‑007 (capacidad y degradación controlada). | ARCH‑001 §1. |
| **Alternativas consideradas** | ALT‑001 (Monolito Modular – seleccionada), ALT‑002 (Microservicios – descartada por complejidad), ALT‑003 (Hexagonal Completa – descartada por “ceremonia excesiva”). | ARCH‑001 §4. |
| **Por qué se descartaron** | *Microservicios*: “complejidad excesiva” (ADR‑001). *Hexagonal Completa*: “ceremonia excesiva” y se adopta solo como patrón interno en CMP‑002 (ADR‑001). | ADR‑001. |
| **Atributo con más peso** | **Simplitud** (peso 0.4) – derivado de modificabilidad y testabilidad, considerados críticos (BR‑004). | Matriz (ARCH‑001 §5). |
| **Trade‑offs** | Menor aislamiento físico que microservicios (RISK‑001), pero se compensa con filtros de base de datos y token hashing. | ADR‑001 (trade‑offs). |
| **Qué dice cada ADR** | ADR‑001: “Selección de Monolito Modular” – justifica la decisión por aislamiento lógico y alta testabilidad, menciona trade‑offs de aislamiento físico. | ADR‑001. |
| **Por qué no microservicios** | Complejidad operativa y necesidad de transacciones distribuidas que no aporta valor para el MVP; la restricción CON‑002 (respaldo/recuperación) favorece la simplicidad del monolito. | ADR‑001; CON‑002 (ARCH‑001 §2). |
| **Por qué sí/no hexagonal** | Hexagonal se usa **solo** dentro del Quote Engine (CMP‑002) para aislar dominio de infraestructura, pero no como arquitectura global porque se consideró “ceremonia excesiva”. | ALT‑003 (descartada) y patrones (ARCH‑001 §12). |
| **Problema de cada patrón** | *Strategy*: variabilidad de reglas de cálculo e impuestos sin tocar el dominio (BR‑004, BR‑017). *Repository*: aislamiento de persistencia por tenant y facilidad de pruebas (RNF‑001, AC‑031). | ARCH‑001 §12. |
| **Qué recomendación de IA conviene rechazar** | No aparecen recomendaciones de IA en el paquete; por lo tanto, no hay nada que rechazar. | (ausencia de referencias a IA). |
| **Qué cambia si la carga crece mucho** | Escalabilidad prevista: ESC‑001 (escalado horizontal de la aplicación y Scheduler), ESC‑002 (particionamiento lógico por `tenant_id`). Si se supera la capacidad, ESC‑003 propone migrar CMP‑004 (Notification Service) y CMP‑005 (Document Generator) a servicios independientes, manteniendo el núcleo monolítico. | ARCH‑001 §17. |
| **Dónde están los riesgos** | RISK‑001 (fuga de datos entre tenants) por error en filtros de base de datos; riesgo implícito de saturación del Scheduler (no detallado). | ARCH‑001 §13. |

---

## Veredicto final

| Estado | Comentario |
|--------|------------|
| **REQUIERE CAMBIOS** | La mayoría de los criterios se cumplen, pero la **justificación de la decisión** y la **asignación de pesos en la matriz** carecen de evidencia documental suficiente (referencias a Business Rules inexistentes, ausencia de datos cuantitativos). Además, la mitigación del riesgo RISK‑001 y el plan de escalado bajo alta carga necesitan mayor detalle. |

### Lista priorizada de acciones correctivas

1. **Refuerzo de la matriz de decisión**  
   - Incluir los Business Rules citados (p.ej., BR‑004) y describir cómo cada driver se traduce en los pesos.  
   - Añadir datos empíricos (pruebas de carga, estimaciones de esfuerzo) que sustenten las puntuaciones (5/2/4).  
   - Documentar la metodología de puntuación (criterios de evaluación, quién la realizó, cuándo).

2. **Ampliar el ADR‑001**  
   - Incorporar un análisis comparativo (coste, tiempo de desarrollo, operatividad) entre monolito, microservicios y arquitectura hexagonal.  
   - Registrar decisiones de “no usar hexagonal global” con argumentos técnicos (p.ej., número estimado de interfaces, overhead de adapters).

3. **Plan de mitigación de RISK‑001**  
   - Definir pruebas automatizadas de filtros de
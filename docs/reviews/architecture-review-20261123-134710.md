## Evaluación contra la rúbrica  

| # | Pregunta de la rúbrica | Resultado | Evidencia (cita ID) | Acción correctiva recomendada |
|---|------------------------|-----------|---------------------|------------------------------|
| 1 | ¿La arquitectura responde a la SPEC? | **CUMPLE** | La arquitectura está referenciada a `SPEC-001` (cabecera del paquete) y la tabla de trazabilidad enlaza cada requisito funcional (`RF‑xxx`) y no funcional (`RNF‑xxx`) con drivers, ADR y componentes (ver tabla en **16. Trazabilidad**). | Ninguna. |
| 2 | ¿Los principales drivers están identificados y vienen de requisitos reales? | **CUMPLE** | Los drivers (`DRV‑001 … DRV‑010`) hacen referencia explícita a requisitos (`RNF‑001`, `RF‑007`, etc.) en la lista de drivers y en la tabla de trazabilidad. | Ninguna. |
| 3 | ¿Se consideraron las restricciones? | **PARCIAL** | Las restricciones (`CON‑001 … CON‑003`) aparecen listadas en la sección **2. Restricciones**, pero no se muestra cómo influyen en la decisión de arquitectura (p.ej. cómo el MVP en español afecta la modularidad). | Añadir una sección que explique el impacto de cada restricción sobre la alternativa elegida y, si procede, ajustar la matriz de decisión o los componentes. |
| 4 | ¿Se compararon al menos 3 alternativas? | **PARCIAL** | Se enumeran tres alternativas (`ALT‑001 Monolito Modular`, `ALT‑002 Microservicios`, `ALT‑003 Hexagonal`). Sin embargo, la tercera alternativa se describe como “patrón interno” y no como una arquitectura completa, por lo que la comparación no es exhaustiva. | Incluir una alternativa arquitectónica distinta (p.ej. “Servicios orientados” o “Serverless”) con sus propios criterios y puntuaciones, o ampliar la descripción de la alternativa hexagonal para que sea comparable a nivel de arquitectura. |
| 5 | ¿La decisión está justificada? ¿Los pesos de la matriz están justificados y no inventados para favorecer una opción? | **CUMPLE** | La justificación está en **ADR‑001** (contexto, drivers atendidos, trade‑offs) y la metodología de la matriz explica que los pesos provienen de los drivers críticos de la SPEC (p.ej. “Simplitud 0.4 por modificabilidad y testabilidad (BR‑004)”). | Mantener la documentación de los pesos; si se añaden nuevas alternativas, revisar y volver a justificar los pesos. |
| 6 | ¿Los atributos de calidad influyeron realmente en la decisión? | **PARCIAL** | Los atributos de calidad (Modificabilidad, Testabilidad, Seguridad) están declarados, pero la matriz de decisión usa criterios “Simplitud”, “Aislamiento” y “Rendimiento” que no están mapeados directamente a esos atributos. | Añadir una tabla de mapeo que relacione cada atributo de calidad con los criterios de la matriz, o incluir los atributos como criterios explícitos en la matriz. |
| 7 | ¿Las responsabilidades están separadas? ¿Componentes y fronteras coherentes? | **CUMPLE** | La lista de componentes (`CMP‑001 … CMP‑010`) muestra separación clara de responsabilidades; el diagrama de contexto (`context.mmd`) refleja límites lógicos coherentes. | Ninguna. |
| 8 | ¿Cada patrón tiene un problema de diseño concreto? | **CUMPLE** | En **12. Patrones** se indica: *Strategy* resuelve la variabilidad de reglas de cálculo e impuestos; *Repository* abstrae la persistencia para aislar tenants. | Ninguna. |
| 9 | ¿Riesgos y supuestos explícitos? | **CUMPLE** | Riesgo `RISK‑001` (fuga de datos entre tenants) y supuesto `PostgreSQL` están declarados en secciones **13. Riesgos** y **14. Supuestos**. | Ninguna. |
|10| ¿Puede el equipo defenderla sin depender de la IA? | **CUMPLE** | Todas las decisiones están documentadas en artefactos humanos (ADR, matriz, trazabilidad). No aparecen recomendaciones de IA como decisiones finales. | Ninguna. |
|11| ¿Hay trazabilidad REQ → DRV → ADR → CMP? | **CUMPLE** | La tabla de trazabilidad (**16. Trazabilidad**) enlaza cada requisito con driver, ADR y componentes. | Ninguna. |
|12| ¿Se evita presentar recomendaciones de IA como decisiones humanas (ADR en Propuesta)? | **CUMPLE** | El ADR está marcado como **estado: Propuesta** y la arquitectura tiene **Status: PROPOSED**, lo que indica que aún no es una decisión definitiva. | Ninguna. |

### Resumen de hallazgos críticos  

- **Restricciones** (item 3) y **atributos de calidad** (item 6) están presentes pero no están integrados de forma explícita en la justificación de la decisión.  
- La **comparación de alternativas** (item 4) necesita una tercera alternativa verdaderamente arquitectónica o una mayor profundidad en la evaluación de la alternativa hexagonal.  

## Preguntas de defensa (respuestas basadas en el paquete)

| Pregunta | Respuesta (cita) |
|----------|------------------|
| **Qué requisito condicionó más** | `RF‑007` (Inmutabilidad de documentos) y `RNF‑001` (Aislamiento lógico) aparecen como drivers críticos (`DRV‑002`, `DRV‑001`) y fueron citados en la justificación del ADR (`ADR‑001`). |
| **Drivers principales** | `DRV‑001` (Aislamiento lógico), `DRV‑003` (Rendimiento), `DRV‑004` (Auditabilidad), `DRV‑005` (Disponibilidad), `DRV‑007` (Capacidad y degradación controlada) – todos listados en **1. Drivers**. |
| **Alternativas evaluadas** | `ALT‑001 Monolito Modular` (seleccionada), `ALT‑002 Microservicios` (descartada por “complejidad excesiva”), `ALT‑003 Hexagonal` (adoptada como patrón interno) – sección **4. Alternativas**. |
| **Por qué se descartó Microservicios** | En **4. Alternativas** y **ADR‑001** se indica “complejidad excesiva” y “menor aislamiento físico que microservicios, pero suficiente con filtros de base de datos”. |
| **Atributo con más peso** | En la matriz, el criterio **Simplitud** tiene el mayor peso (0.4) y está asociado a los drivers de **Modificabilidad** y **Testabilidad** (tabla de atributos). |
| **Trade‑offs principales** | Según **ADR‑001**, el trade‑off es “Menor aislamiento físico que microservicios, pero suficiente con filtros de base de datos”. |
| **Qué dice cada ADR** | Sólo existe `ADR‑001` que documenta la **Selección de Monolito Modular**, su contexto, drivers atendidos y trade‑offs. |
| **Por qué no microservicios** | Ver respuesta anterior; la complejidad y la necesidad de transacciones distribuidas fueron consideradas excesivas para el MVP. |
| **Por qué sí/no hexagonal** | La arquitectura adopta el **patrón Hexagonal** dentro del módulo `Quote Engine` (componente `CMP‑002`) para aislar la lógica de dominio de la infraestructura (ver **12. Patrones**). No se presenta como arquitectura alternativa completa. |
| **Problema de cada patrón** | *Strategy*: variabilidad de reglas de cálculo e impuestos sin modificar el motor de cotización (`BR‑004`, `BR‑017`). *Repository*: necesidad de aislamiento por tenant y pruebas unitarias (`RNF‑001`, `AC‑031`). |
| **Qué recomendación de IA conviene rechazar** | No hay recomendaciones explícitas de IA en los artefactos; todas las decisiones están documentadas por humanos. |
| **Qué cambia si la carga crece mucho** | No se discute explícitamente en el paquete; sin embargo, la arquitectura monolítica modular puede requerir **escalado horizontal del proceso de trabajo** (p.ej. más workers) y potencialmente una migración a microservicios en componentes críticos. |
| **Dónde están los riesgos** | `RISK‑001`: fuga de datos entre tenants por error en filtros (sección **13. Riesgos**). |

## Veredicto final  

**REQUIERE CAMBIOS**  

### Lista priorizada de cambios recomendados  

1. **Integrar las restricciones en la toma de decisiones** (alta prioridad).  
   - Añadir una sección que explique cómo `CON‑001` (MVP en español), `CON‑002` (Respaldo 30 días) y `CON‑003` (HTTPS, secretos) influyen en la arquitectura elegida y en la puntuación de la matriz.  

2. **Alinear atributos de calidad con la matriz de decisión** (alta prioridad).  
   - Crear un mapeo explícito entre los atributos (`Modificabilidad`, `Testabilidad`, `Seguridad`) y los criterios (`Simplitud`, `Aislamiento`, `Rendimiento`).  
   - Si se considera necesario, añadir los atributos como criterios propios en la matriz.  

3. **Ampliar la comparación de alternativas** (media prioridad).  
   - Definir una tercera alternativa arquitectónica completa (p.ej. “Arquitectura basada en servicios” o “Serverless”) con sus propios pros/cons y puntuaciones, o profundizar la evaluación de la alternativa hexagonal como arquitectura alternativa.  

4. **Documentar el plan de escalabilidad** (media prioridad).  
   - Incluir un apartado que describa cómo la arquitectura responderá a un aumento significativo de carga (más workers, partición de base de datos, posible migración parcial a microservicios).  

5. **Revisar y validar los pesos de la matriz** (baja prioridad).  
   - Involucrar a stakeholders (product owner, arquitecto de seguridad) para confirmar que los pesos (0.4, 0.3, 0.3) reflejan la prioridad real de los drivers.  

Una
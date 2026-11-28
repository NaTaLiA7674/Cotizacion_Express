## 1. Evaluación contra la rúbrica  

| # | Pregunta de la rúbrica | Resultado | Evidencia (cita IDs) | Acción correctiva recomendada |
|---|------------------------|-----------|----------------------|------------------------------|
| 1 | ¿La arquitectura responde a la SPEC? | **PARCIAL** | – El paquete indica **Spec Ref: SPEC‑001** (ARCH‑001). <br>– Sólo se muestra trazabilidad de algunos requisitos funcionales (RF‑001, RF‑006, …) a componentes (sección 16). No hay una tabla que demuestre que **todos** los requisitos de SPEC‑001 están cubiertos. | Añadir una matriz de trazabilidad completa **REQ → DRV → ADR → CMP** que incluya cada requisito de SPEC‑001. |
| 2 | ¿Los principales drivers están identificados y vienen de requisitos reales? | **CUMPLE** | Drivers listados (DRV‑001 … DRV‑010) hacen referencia explícita a requisitos no‑funcionales (RNF‑001, RNF‑002, …) y funcionales (RF‑007, RF‑023, …). | Ninguna. |
| 3 | ¿Se consideraron las restricciones? | **CUMPLE** | Restricciones CON‑001, CON‑002, CON‑003 aparecen en la sección 2 y se reflejan en decisiones de arquitectura (backup 30 días, HTTPS, uso de secretos). | Ninguna. |
| 4 | ¿Se compararon al menos 3 alternativas? | **CUMPLE** | Alternativas declaradas: ALT‑001 (Monolito Modular), ALT‑002 (Microservicios), ALT‑003 (Hexagonal) (sección 4). | Ninguna. |
| 5 | ¿La decisión está justificada? ¿Los pesos de la matriz están justificados y no inventados para favorecer una opción? | **PARCIAL** | Justificación de la decisión en ADR‑001 (sección 10) menciona los drivers atendidos, pero la **matriz de decisión** (sección 5) no explica **por qué** los pesos (0.4, 0.3, 0.3) fueron elegidos ni por qué los valores de puntuación (5,2,…) son realistas. | Documentar la metodología de asignación de pesos y puntuaciones (p.ej., mediante workshops con stakeholders, análisis de histórico). |
| 6 | ¿Los atributos de calidad influyeron realmente en la decisión? | **PARCIAL** | Atributos de calidad (Modificabilidad, Testabilidad, Seguridad) están listados (sección 3) pero la matriz de decisión usa criterios “Simplicidad”, “Aislamiento” y “Rendimiento”, sin vínculo explícito a los atributos de calidad. | Añadir una tabla que relacione cada atributo de calidad con los criterios de la matriz y, si corresponde, ajustar los pesos. |
| 7 | ¿Las responsabilidades están separadas? ¿Componentes y fronteras coherentes? | **CUMPLE** | Componentes CMP‑001 … CMP‑010 (sección 8) están claramente delimitados por dominio (Tenant Manager, Quote Engine, Audit Log, etc.). El diagrama conceptual (context.mmd) muestra interacciones bien definidas. | Ninguna. |
| 8 | ¿Cada patrón tiene un problema de diseño concreto? | **PARCIAL** | Patrones declarados (Strategy, Repository) (sección 12) pero no se indica **qué problema** resuelven (p.ej., “Strategy para variabilidad en cálculo de impuestos”). | Añadir una breve descripción del problema que cada patrón aborda y por qué se eligió. |
| 9 | ¿Riesgos y supuestos explícitos? | **CUMPLE** | Riesgo RISK‑001 (fuga de datos entre tenants) (sección 13). Supuesto de base de datos relacional PostgreSQL (sección 14). | Ninguna. |
|10| ¿Puede el equipo defenderla sin depender de la IA? | **CUMPLE** | Decisiones documentadas en ADR‑001, matriz de decisión y patrones; no hay referencias a recomendaciones generadas por IA. | Ninguna. |
|11| ¿Hay trazabilidad REQ → DRV → ADR → CMP? | **PARCIAL** | Se muestra trazabilidad **REQ → CMP** (sección 16) y **DRV → CMP** (sección 1). Existe ADR‑001 (DRV‑001, DRV‑003, DRV‑004, DRV‑005, DRV‑007). Falta una cadena explícita que conecte cada **ADR** con los **drivers** y con los **componentes** en una única tabla. | Crear una tabla de trazabilidad completa que incluya **ADR** como nodo intermedio. |
|12| ¿Se evita presentar recomendaciones de IA como decisiones humanas (ADR en Propuesta)? | **CUMPLE** | ADR‑001 está marcada como “Propuesta” pero su contenido es una decisión humana basada en drivers y trade‑offs; no hay indicios de que provenga de IA. | Ninguna. |

---

## 2. Preguntas de defensa (respuestas basadas exclusivamente en el paquete)

| Pregunta | Respuesta (evidencia) |
|----------|-----------------------|
| **Qué requisito condicionó más la decisión?** | El **driver de Rendimiento (DRV‑003 – RNF‑002)** tiene peso alto (0.3) en la matriz y obtuvo la máxima puntuación (5) para el Monolito Modular, convirtiéndose en el factor crítico. |
| **Drivers principales** | DRV‑001 (aislamiento lógico), DRV‑003 (rendimiento), DRV‑004 (auditabilidad), DRV‑005 (disponibilidad), DRV‑007 (capacidad y degradación controlada) – todos citados en ADR‑001. |
| **Alternativas consideradas** | ALT‑001 (Monolito Modular – seleccionada), ALT‑002 (Microservicios – descartada por “complejidad excesiva”), ALT‑003 (Hexagonal – adoptada como patrón interno del Quote Engine). |
| **Por qué se descartó microservicios?** | En ADR‑001 se indica “Menor aislamiento físico que microservicios, pero suficiente con filtros de base de datos”. La justificación menciona **complejidad** y **transacciones distribuidas** como motivos de descarte. |
| **Por qué sí/ no hexagonal?** | Hexagonal (ALT‑003) se adopta **internamente** para el Quote Engine (CMP‑002) con el objetivo de aislar la lógica de dominio de infraestructura, cumpliendo con el driver de **aislamiento lógico** (DRV‑001). |
| **Atributo de calidad con mayor peso** | En la matriz, el criterio con mayor peso es **Simplicidad (0.4)**, aunque no está directamente vinculado a los atributos de calidad declarados (Modificabilidad, Testabilidad, Seguridad). |
| **Trade‑offs principales** | - **Aislamiento**: menor que en microservicios, mitigado con filtros globales (`tenant_id`). <br>- **Rendimiento**: alto puntaje para monolito, pero se asume que la carga será manejable dentro de una única base de datos. |
| **Qué dice cada ADR** | Sólo existe **ADR‑001** (Selección de Monolito Modular). Expone contexto (multi‑tenancy, alta testabilidad), drivers atendidos, decisión y trade‑offs. |
| **Problema que resuelve cada patrón** | - **Strategy**: permite cambiar la lógica de cálculo de impuestos sin tocar el resto del dominio (variabilidad de reglas fiscales). <br>- **Repository**: abstrae el acceso a la base de datos, facilitando pruebas unitarias y sustitución de la capa de persistencia (relacionado con la **Testabilidad** crítica). |
| **Recomendación de IA que conviene rechazar** | No hay recomendaciones explícitas de IA en el paquete; por lo tanto, no hay nada que rechazar. |
| **Qué cambia si la carga crece mucho** | El monolito modular podría requerir **escalado horizontal** de la capa de aplicación y/o **sharding** de la base de datos. En ausencia de una arquitectura de microservicios, la capacidad de escalar de forma independiente cada sub‑dominio está limitada. |
| **Dónde están los riesgos** | **RISK‑001** – “Fuga de datos entre tenants por error en filtros”. Este riesgo está directamente ligado al driver de aislamiento lógico (DRV‑001). |

---

## 3. Veredicto

| Estado | Comentario |
|--------|------------|
| **REQUIERE CAMBIOS** | La arquitectura muestra una base sólida, pero hay **deficiencias de trazabilidad y de justificación de la matriz de decisión** que impiden una defensa completa sin ambigüedades. |

### Lista priorizada de cambios necesarios

| Prioridad | Acción | Justificación |
|-----------|--------|----------------|
| **1** | **Completar la trazabilidad REQ → DRV → ADR → CMP** (tabla única). | Cumple con la rúbrica #11 y permite al equipo demostrar cobertura total de la SPEC. |
| **2** | **Documentar la metodología de asignación de pesos y puntuaciones** en la matriz de decisión. | Resuelve la rúbrica #5 y aporta transparencia a la decisión. |
| **3** | **Vincular explícitamente los atributos de calidad** (Modificabilidad, Testabilidad, Seguridad) a los criterios de la matriz (p.ej., Simplicidad → Modificabilidad).
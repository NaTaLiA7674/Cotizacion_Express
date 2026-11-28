## Evaluación contra la rúbrica  

| Nº | Criterio de la rúbrica | Resultado | Evidencia (cita IDs) | Comentario / Acción correctiva |
|----|------------------------|-----------|----------------------|--------------------------------|
| 1 | ¿La arquitectura responde a la SPEC? | **CUMPLE** | `ARCH-001` (spec_ref: SPEC‑001 v0.3 FROZEN) – tabla de trazabilidad REQ → … (sección 16) | – |
| 2 | ¿Los principales drivers están identificados y vienen de requisitos reales? | **CUMPLE** | Sección 1 – drivers DRV‑001 … DRV‑010 con referencias a RF, RNF, BR, AC | – |
| 3 | ¿Se consideraron las restricciones? | **CUMPLE** | Sección 2 – restricciones CON‑001 … CON‑008 | – |
| 4 | ¿Se compararon al menos 3 alternativas? | **CUMPLE** | Sección 4 – ALT‑001 … ALT‑004 (4 alternativas) | – |
| 5 | ¿La decisión está justificada? ¿Los pesos de la matriz están justificados y no inventados para favorecer una opción? | **CUMPLE** (con observación) | Sección 5 – matriz de decisión, justificación de pesos vinculada a drivers (DRV‑003,‑005,‑001,‑004,‑006,‑008). Se incluye análisis de sensibilidad. | **Acción correctiva**: añadir evidencia empírica (pruebas de carga, benchmark) que respalde los valores “5‑3‑4‑5‑4” y los pesos asignados. |
| 6 | ¿Los atributos de calidad influyeron realmente en la decisión? | **CUMPLE** | Sección 3 – atributos de calidad; matriz incluye Simplicidad, Consistencia, Seguridad, Testabilidad, Evolutividad (todos mapeados a drivers). | – |
| 7 | ¿Las responsabilidades están separadas? ¿Componentes y fronteras coherentes? | **CUMPLE** | Sección 8 – lista de componentes CMP‑001 … CMP‑013; Sección 12 – patrones (Layered, Ports‑and‑Adapters, etc.). | – |
| 8 | ¿Cada patrón tiene un problema de diseño concreto? | **CUMPLE** | Tabla de patrones (sección 12) enlaza cada patrón con un driver/BR concreto (p.ej. “Unit of Work → Idempotencia y auditoría consistentes” – DRV‑003). | – |
| 9 | ¿Riesgos y supuestos explícitos? | **CUMPLE** | Sección 13 – riesgos RISK‑001 … RISK‑010; Sección 14 – supuestos. | – |
|10| ¿Puede el equipo defenderla sin depender de la IA? | **CUMPLE** | Toda la justificación es humana (matriz, sensibilidad, ADR, decisiones). No aparecen “recomendaciones de IA” como decisiones. | – |
|11| ¿Hay trazabilidad REQ → DRV → ADR → CMP? | **CUMPLE** | Tabla de trazabilidad (sección 16) muestra la cadena completa. | – |
|12| ¿Se evita presentar recomendaciones de IA como decisiones humanas (ADR en Propuesta)? | **CUMPLE** | Los ADR están marcados como “Propuesta” y no se citan como decisiones de IA. | – |

### Resumen de hallazgos críticos
- **Peso de la matriz**: aunque está justificado con drivers, falta evidencia cuantitativa (pruebas de rendimiento, métricas de complejidad) que respalde los valores numéricos.  
- **Patrón Hexagonal**: se menciona que se descarta como estilo global (ALT‑003) y que se aplica “localmente” en cálculo, PDF y notificaciones, pero no se detalla qué partes del monolito usan puertos/adaptadores ni por qué esa decisión satisface los drivers.  
- **Plan de escalado**: la sección 17 enumera pasos (ESC‑001 … ESC‑004) pero carece de estimaciones de esfuerzo/tiempo y de criterios de disparo claros.  

## Respuestas a las pruebas de defensa  

| Pregunta | Respuesta (basada en el paquete) |
|----------|-----------------------------------|
| **Qué requisito condicionó más** | El requisito que más influyó fue **DRV‑005 – Viabilidad en plazo y simplicidad** (derivado de CON‑001, CON‑004 y la necesidad de entregar P0 antes del 03‑12‑2026). |
| **Drivers** | DRV‑001 a DRV‑010 (sección 1) – cubren aislamiento, integridad, consistencia, seguridad, viabilidad, testabilidad, auditoría, mantenibilidad, usabilidad y determinismo PDF. |
| **Alternativas** | ALT‑001 (Monolito modular – **seleccionada**), ALT‑002 (Microservicios), ALT‑003 (Hexagonal completa), ALT‑004 (Serverless/FaaS) – todas descritas en sección 4. |
| **Por qué se descartaron** | - **Microservicios (ALT‑002)**: “transacciones distribuidas y sobrecarga operativa” (sección 4). <br> - **Hexagonal completa (ALT‑003)**: “estilo global; se aplica localmente en cálculo, PDF y notificaciones” (sección 4). <br> - **Serverless (ALT‑004)**: “dependencia de proveedor, cold starts y debugging costoso” (sección 4). |
| **Atributo con más peso** | **Simplitud** (peso 0.25) y **Consistencia transaccional** (peso 0.25) son los mayores; ambos están directamente vinculados a DRV‑003 y DRV‑005. |
| **Trade‑offs principales** | - Simplicidad vs. Evolutividad: se sacrifica algo de evolutividad (peso 0.15) para ganar una única base de despliegue. <br> - Consistencia vs. Escalabilidad: se elige una transacción única por caso de uso (ALT‑001) en lugar de transacciones distribuidas (ALT‑002). |
| **Qué dice cada ADR** (resumen) | - **ADR‑001**: adopción del monolito modular. <br> - **ADR‑002**: stack Python + FastAPI. <br> - **ADR‑003**: SQLite WAL (con ruta a PostgreSQL). <br> - **ADR‑004**: multi‑tenancy con esquema compartido y `tenant_id`. <br> - **ADR‑005/006**: autenticación y autorización con tokens opacos y RBAC. <br> - **ADR‑007**: API REST OpenAPI‑first, idempotencia. <br> - **ADR‑008/009**: cálculo con `Decimal` y numeración por tenant/año. <br> - **ADR‑010**: PDF síncrono con ReportLab, almacenado como BLOB. <br> - **ADR‑011/012**: tokens públicos y versionado de snapshots. <br> - **ADR‑013**: conversión a pedido única e idempotente. <br> - **ADR‑014**: estrategia de pruebas y trazabilidad AC. <br> - **ADR‑015/016**: despliegue simple y compartición manual. |
| **Por qué no microservicios** | Porque implicaría “transacciones distribuidas y sobrecarga operativa” (ALT‑002 descartada, sección 4) y la restricción CON‑008 (equipo pequeño, sin Kubernetes). |
| **Por qué sí/no hexagonal** | Se descarta como estilo **global** (ALT‑003) por complejidad innecesaria; sin embargo, se usa **localmente** mediante puertos/adaptadores en los módulos de cálculo, PDF y notificaciones (sección 12). |
| **Problema de cada patrón** | - **Modular Monolith**: necesidad de consistencia transaccional y simplicidad (DRV‑003,‑005). <br> - **Layered Architecture**: evitar contaminación de reglas de dominio por frameworks (DRV‑008). <br> - **Ports‑and‑Adapters (local)**: pruebas deterministas sin dependencias externas (DRV‑006,‑010). <br> - **Repository con tenant**: aislamiento de datos (DRV‑001). <br> - **Strategy**: variabilidad de reglas de cálculo sin condicionales dispersos (BR‑004/017). <br> - **Unit of Work**: garantizar una única transacción por caso de uso (BR‑021). <br> - **State Machine**: impedir estados inválidos en cotización/pedido (AC‑010/017). |
| **Qué recomendación de IA conviene rechazar** | No hay recomendaciones explícitas de IA en el paquete; sin embargo, la **alternativa ALT‑004 (Serverless/FaaS)**, que suele ser sugerida por herramientas automáticas, está descartada por “dependencia de proveedor, cold starts
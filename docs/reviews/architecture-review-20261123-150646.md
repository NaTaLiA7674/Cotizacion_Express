## 1. Evaluación contra la rúbrica  

| # | Pregunta de la rúbrica | Cumplimiento | Evidencia (cita IDs) | Comentario / Acción correctiva |
|---|------------------------|--------------|----------------------|--------------------------------|
| 1 | ¿La arquitectura responde a la SPEC? | **CUMPLE** | `ARCH-001` (spec_ref: SPEC‑001 v0.3 FROZEN) ; `CON-002` (la SPEC está “FROZEN”) | Ninguna acción requerida. |
| 2 | ¿Los principales drivers están identificados y vienen de requisitos reales? | **CUMPLE** | Sección **Drivers** (DRV‑001 … DRV‑010) con referencias a RF, RNF, BR, AC (p.ej. DRV‑001 → RF‑001/002/003/004/019/025/026, RNF‑001, …) | Mantener la trazabilidad actualizada cuando se añadan nuevos requisitos. |
| 3 | ¿Se consideraron las restricciones? | **CUMPLE** | Sección **Restricciones** (CON‑001 … CON‑008) y su influencia explícita en decisiones (p.ej. CON‑004 → SQLite WAL, CON‑008 → “sin Kubernetes”) | Revisar que futuras decisiones de infraestructura respeten siempre estas CON. |
| 4 | ¿Se compararon al menos 3 alternativas? | **CUMPLE** | Alternativas listadas: ALT‑001, ALT‑002, ALT‑003, ALT‑004 (4 opciones) | Ninguna. |
| 5 | ¿La decisión está justificada? ¿Los pesos de la matriz están justificados y no inventados para favorecer una opción? | **CUMPLE (PARCIAL)** | Matriz de decisión (sección 5) y justificación de pesos (p.ej. “los pesos se derivan de los drivers: simplicidad y consistencia 0.25 cada uno por DRV‑003/005”) | **Acción:** complementar la justificación con datos empíricos (p.ej. estimaciones de esfuerzo, pruebas de carga) para evitar la percepción de “pesos inventados”. |
| 6 | ¿Los atributos de calidad influyeron realmente en la decisión? | **CUMPLE** | Tabla **Atributos de calidad** (sección 3) y su vínculo a la matriz (criterios: Simplicidad, Consistencia transaccional, Seguridad/aislamiento, Testabilidad, Evolutividad) | Ninguna. |
| 7 | ¿Las responsabilidades están separadas? ¿Componentes y fronteras coherentes? | **CUMPLE** | Lista de componentes (CMP‑001 … CMP‑013) y patrón **Layered Architecture** (sección 12) | Ninguna. |
| 8 | ¿Cada patrón tiene un problema de diseño concreto? | **CUMPLE** | Tabla **Patrones y justificación** (sección 12) enlaza cada patrón a drivers y a problemas concretos (p.ej. “Strategy → variabilidad sin condicionales dispersos” para DRV‑004) | Ninguna. |
| 9 | ¿Riesgos y supuestos explícitos? | **CUMPLE** | Sección **Riesgos** (RISK‑001 … RISK‑007) y **Supuestos** (sección 14) | Añadir planes de mitigación medibles para RISK‑002 y RISK‑006. |
|10| ¿Puede el equipo defenderla sin depender de la IA? | **CUMPLE** | No aparecen recomendaciones de IA; todos los ADR están marcados como “Propuesta” y son documentos humanos. | Ninguna. |
|11| ¿Hay trazabilidad REQ → DRV → ADR → CMP? | **CUMPLE** | Tabla **Trazabilidad** (sección 16) muestra la cadena completa (p.ej. RF‑001 → DRV‑001 → ADR‑004, ADR‑005 → CMP‑002, CMP‑003, CMP‑013) | Mantener la tabla actualizada. |
|12| ¿Se evita presentar recomendaciones de IA como decisiones humanas (ADR en Propuesta)? | **CUMPLE** | No se citan recomendaciones de IA; los ADR son decisiones de arquitectura propias. | Ninguna. |

### Resumen de cumplimiento
- **CUMPLE** en 10 de 12 ítems.  
- **PARCIAL** en el ítem 5 (justificación de pesos) y, de forma implícita, en el ítem 9 (mitigación de riesgos críticos no cuantificada).  

## 2. Preguntas de defensa (respuestas desde el paquete)

| Pregunta | Respuesta (con referencia) |
|----------|----------------------------|
| **Qué requisito condicionó más** | **RF‑005** (integridad del cálculo) y **RF‑007** (PDF determinista) impulsaron los drivers DRV‑002 y DRV‑010, que a su vez dieron mayor peso a *Consistencia transaccional* y *Determinismo PDF* en la matriz (ver tabla de atributos y matriz de decisión). |
| **Drivers principales** | DRV‑001 (aislamiento de tenants), DRV‑002 (integridad de cálculo), DRV‑003 (consistencia e idempotencia), DRV‑004 (seguridad), DRV‑005 (viabilidad y simplicidad). |
| **Alternativas consideradas** | ALT‑001 (Monolito modular – **seleccionada**), ALT‑002 (Microservicios por dominio), ALT‑003 (Hexagonal completa), ALT‑004 (Serverless/FaaS). |
| **Por qué se descartaron ALT‑002, ALT‑003, ALT‑004** | - **ALT‑002**: “transacciones distribuidas y sobrecarga operativa” (sección 4). <br> - **ALT‑003**: “estilo global; se aplica localmente en cálculo, PDF y notificaciones” (sección 4). <br> - **ALT‑004**: “dependencia de proveedor, cold starts y debugging costoso” (sección 4). |
| **Atributo con más peso** | **Simplicidad** (peso 0.25) y **Consistencia transaccional** (peso 0.25) – ambos derivados de DRV‑003 y DRV‑005 (ver “Metodología de la matriz”). |
| **Trade‑offs principales** | - **Simplicidad vs Evolutividad**: se prioriza un despliegue sencillo (monolito) sacrificando cierta flexibilidad futura (evolutividad 0.15). <br> - **Consistencia vs Escalabilidad**: se elige una única transacción por caso de uso, lo que limita la concurrencia de SQLite (RISK‑002). |
| **Qué dice cada ADR (resumen)** | - **ADR‑001**: adopción de monolito modular. <br> - **ADR‑002**: stack Python + FastAPI. <br> - **ADR‑003**: SQLite WAL (con ruta a PostgreSQL). <br> - **ADR‑004**: multi‑tenancy con esquema compartido y `tenant_id`. <br> - **ADR‑005/006**: autenticación y autorización (sesiones opacas, RBAC). <br> - **ADR‑007**: API REST OpenAPI‑first, idempotencia. <br> - **ADR‑008**: cálculo monetario con `Decimal`. <br> - **ADR‑009**: numeración transaccional por tenant y año. <br> - **ADR‑010**: PDF síncrono con ReportLab, BLOB. <br> - **ADR‑011**: tokens públicos opacos, hash, expiración. <br> - **ADR‑012**: versionado e inmutabilidad de snapshots. <br> - **ADR‑013**: conversión a pedido única e idempotente. <br> - **ADR‑014**: estrategia de pruebas y trazabilidad AC. <br> - **ADR‑015**: despliegue simple con Uvicorn + proxy TLS + backups SQLite. <br> - **ADR‑016**: compartición manual sin proveedores externos. |
| **Por qué no microservicios** | Justificado en ALT‑002 (sección 4): “transacciones distribuidas y sobrecarga operativa”. Además, la restricción **CON‑008** (equipo pequeño) y **CON‑004** (sin infra externa obligatoria) hacen inviable la complejidad operativa de microservicios. |
| **Por qué sí/no hexagonal** | Se descarta la **hexagonal completa** (ALT‑003) por ser “estilo global”; sin embargo, se aplica **Ports‑and‑Adapters local** en los componentes críticos (cálculo, PDF, rate‑limit) – tabla “Patrones y justificación”. |
| **Problema de cada patrón** | - **Modular Monolith**: necesidad de consistencia transaccional y despliegue sencillo (DRV‑003, DRV‑005). <br> - **Layered Architecture**: evitar contaminación de reglas de dominio por frameworks (DRV‑008).
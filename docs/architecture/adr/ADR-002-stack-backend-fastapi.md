---
id: ADR-002
titulo: Stack backend Python con FastAPI
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-002: Stack backend Python con FastAPI

## Contexto
El repositorio ya usa Python para el orquestador de agentes y pytest. No existe código de aplicación. Se necesita un stack con validación declarativa y generación de OpenAPI.

## Drivers
DRV-005 viabilidad en plazo, DRV-006 testabilidad, DRV-008 mantenibilidad, DRV-009 errores claros.

## Decisión
Usar **Python 3.11+**, **FastAPI**, **Pydantic v2**, **SQLAlchemy 2**, **Alembic**, **Uvicorn** y **pytest/httpx**.

## Alternativas evaluadas
- Node.js + NestJS: rechazada; más ceremonialidad y curva para el equipo.
- Django REST Framework: rechazada; ORM y admin incluidos que no se necesitan y menos control de contratos OpenAPI.
- Java Spring Boot: rechazada; arranque y dependencias más pesadas para el plazo.

## Justificación
FastAPI genera OpenAPI desde los esquemas Pydantic, valida entradas automáticamente y permite probar endpoints con `TestClient`. SQLAlchemy abstrae el motor de base de datos y Alembic versiona el esquema.

## Consecuencias
- Positivas: contratos vivos, pruebas rápidas, ecosistema maduro.
- Negativas: dependencia de anotaciones Correctas; requiere disciplina de esquemas.

## Riesgos y mitigación
Riesgo: errores de validación poco claros. Mitigación: mapa `field_errors` en `problem+json` y esquemas centralizados.

## Requisitos afectados
RF-006, RF-019, RF-022, RNF-002, RNF-006, RNF-011, RNF-012, AC-014, AC-032, AC-034, AC-035, AC-037.

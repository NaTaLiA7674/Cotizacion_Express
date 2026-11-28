---
id: ADR-008
titulo: Cálculo monetario con Decimal y centavos enteros
estado: Propuesta
spec_ref: SPEC-001 v0.3 FROZEN
---

# ADR-008: Cálculo monetario con Decimal y centavos enteros

## Contexto
Las reglas BR-002, BR-003, BR-004, BR-017 y AC-038/039 exigen descuentos por línea, descuento global prorrateado, impuestos por línea, redondeo a 2 decimales y total exacto.

## Drivers
DRV-002 integridad de cálculo, DRV-006 testabilidad, DRV-009 confianza del usuario.

## Decisión
Usar `Decimal` con `ROUND_HALF_UP` en dominio; persistir dinero como **enteros en centavos COP** y porcentajes como basis points. La API serializa dinero como string decimal.

## Alternativas evaluadas
- `float`: rechazada; errores de representación.
- Guardar solo strings: rechazada; operaciones y validación incómodas.
- Dependencia externa de math: rechazada; innecesaria.

## Justificación
Los enteros en centavos garantizan igualdad exacta en BD y suma de líneas = total. El prorrateo asigna el residuo de centavo a la línea de mayor base; en empate, a la de menor posición.

## Consecuencias
- Positivas: determinismo y facilidad de prueba.
- Negativas: conversiones explícitas en capas API/BD.

## Riesgos y mitigación
Riesgo: conversión incorrecta en JSON. Mitigación: esquema Pydantic `Money` y tests de serialización.

## Requisitos afectados
RF-005, RF-006, RF-007, BR-002, BR-003, BR-004, BR-017, BR-020, AC-001, AC-002, AC-003, AC-038, AC-039.

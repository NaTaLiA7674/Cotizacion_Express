---
id: SPEC-001
nombre: Sistema de Domicilios de Restaurantes
version: v0.1
status: PENDING_QUESTIONS
approved_by:
---

## 1. Objetivo
Desarrollar una plataforma de marketplace para la gestión de pedidos de comida a domicilio en Colombia, conectando clientes, restaurantes locales y una flota de repartidores independientes gestionada por la plataforma.

## 2. Contexto
El sistema busca facilitar la intermediación comercial en un radio local, asegurando la trazabilidad del pedido desde su creación hasta la entrega física, manejando pagos exclusivamente contra entrega.

## 3. Alcance
Incluye aplicaciones/vistas para Clientes, Restaurantes, Repartidores y un Panel de Administración. Cubre desde el registro de actores hasta la liquidación manual de reembolsos y calificaciones.

## 4. Actores
- **Cliente:** Realiza pedidos, califica y paga al recibir.
- **Restaurante:** Gestiona menú, acepta pedidos y prepara comida.
- **Repartidor:** Flota independiente que recoge y entrega pedidos.
- **Administrador:** Aprueba registros de restaurantes y gestiona disputas/reembolsos.

## 5. Requisitos funcionales
- **RF-001** — Registro de Restaurantes: Los restaurantes deben poder registrarse y quedar en estado "Pendiente de Aprobación".
- **RF-002** — Gestión de Menú: El restaurante debe poder crear, editar y eliminar productos con sus respectivos precios (impuestos incluidos).
- **RF-003** — Búsqueda por Cobertura: El cliente solo debe ver restaurantes dentro de un radio de 3 km de su ubicación.
- **RF-004** — Gestión de Pedidos: El sistema debe permitir el flujo de estados: Creado, Confirmado, En Preparación, Listo para Recoger, En Camino, Entregado, Cancelado.
- **RF-005** — Cancelación Automática: Si un restaurante no confirma un pedido en 10 minutos, el sistema debe cancelarlo automáticamente.
- **RF-006** — Asignación de Repartidor: El sistema debe asignar un repartidor de la flota independiente a cada pedido confirmado.
- **RF-007** — Sistema de Calificaciones: El cliente debe poder calificar de 1 a 5 estrellas al restaurante y al repartidor de forma independiente.
- **RF-008** — Panel de Administración: Herramienta para aprobar restaurantes y procesar reembolsos manuales.

## 6. Requisitos no funcionales
- **RNF-001** — Concurrencia: El sistema debe soportar al menos 100 pedidos simultáneos sin degradación de servicio.
- **RNF-002** — Notificaciones: Notificaciones push en tiempo real dentro de la app para cambios de estado.
- **RNF-003** — Localización: Soporte para moneda COP y configuración regional de Colombia.

## 7. Reglas de negocio
- **BR-001** — Cancelación por Cliente: El cliente solo puede cancelar el pedido si el restaurante aún no lo ha confirmado.
- **BR-002** — Radio de Cobertura: La distancia máxima entre el cliente y el restaurante es de 3 km lineales.
- **BR-003** — Precios: Todos los precios mostrados al cliente deben incluir impuestos.
- **BR-004** — Pagos: Solo se permite pago contra entrega (efectivo o tarjeta mediante datáfono físico del repartidor).
- **BR-005** — Comisiones: La plataforma factura una comisión al restaurante (gestión externa al flujo de pago inmediato).
- **BR-006** — Tiempo de Respuesta: El restaurante tiene un límite de 10 minutos para aceptar un pedido.

## 8. Flujos principales
1. El Cliente selecciona productos y confirma el pedido (Estado: Creado).
2. El Restaurante recibe notificación y acepta el pedido (Estado: Confirmado).
3. El Sistema asigna un Repartidor.
4. El Restaurante marca el pedido como "Listo para Recoger".
5. El Repartidor recoge el pedido (Estado: En Camino).
6. El Repartidor entrega y confirma el cobro (Estado: Entregado).

## 9. Flujos alternativos
- **Cancelación por tiempo:** Si pasan 10 min sin acción del restaurante, el pedido pasa a "Cancelado" y se notifica al cliente.
- **Cancelación por cliente:** El cliente presiona cancelar antes de la confirmación; el pedido se cierra sin penalidad.

## 10. Casos límite
- **Sin repartidores:** El pedido queda confirmado pero en espera de asignación (requiere definir tiempo de espera máximo).
- **Pedido en el límite de 3km:** El sistema debe validar la posición exacta al momento de intentar crear el pedido.

## 11. Criterios de aceptación
**AC-001**
- Dado un cliente que ha realizado un pedido
- Cuando el restaurante no interactúa con el pedido durante 10 minutos
- Entonces el sistema debe cambiar el estado a "Cancelado" y enviar una notificación push al cliente.
- **Cubre:** RF-005, BR-006

**AC-002**
- Dado un cliente con un pedido en estado "Creado"
- Cuando el cliente selecciona la opción "Cancelar Pedido"
- Entonces el sistema debe permitir la cancelación y no generar ningún cobro ni registro de deuda.
- **Cubre:** RF-004, BR-001

## 12. Dependencias
- Servicio de geolocalización para cálculo de distancias (radio 3km).
- Servicio de notificaciones push.

## 13. Restricciones
- No se integrarán pasarelas de pago online en esta fase.
- No hay seguimiento GPS en tiempo real en el mapa.

## 14. Fuera de alcance
- Pedidos programados para fechas futuras.
- Gestión de propinas dentro de la app.
- Seguimiento por GPS en tiempo real.

## 15. Preguntas abiertas
- **OPEN-Q-015** — ¿Cómo se realiza la asignación del repartidor? (¿Automática al más cercano, por lista de espera, o manual por Admin?) | Prioridad: Crítica | Estado: Pendiente | Responsable: Producto
- **OPEN-Q-016** — ¿Qué sucede si un pedido confirmado no encuentra repartidor disponible tras X minutos? | Prioridad: Importante | Estado: Pendiente | Responsable: Producto
- **OPEN-Q-017** — ¿El repartidor puede rechazar una asignación de pedido? | Prioridad: Importante | Estado: Pendiente | Responsable: Producto

## 16. Trazabilidad
| Requisito / Regla | Criterios de aceptación |
|---|---|
| RF-005 | AC-001 |
| BR-001 | AC-002 |

## 17. Historial de cambios
| Versión | Fecha | Cambio | Impacto | Aprobado por |
|---|---|---|---|---|
| v0.1 | 2023-10-27 | Creación inicial tras respuestas de usuario | Inicial | - |

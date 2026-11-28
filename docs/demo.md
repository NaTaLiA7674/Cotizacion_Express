# Guion de demostración frontend

## Datos de la demo

- Usuario administrador (backend real): `admin@alfa.test` / `demo1234`.
- Usuario vendedor (backend real): `vendedor@alfa.test` / `demo1234`.
- Usuarios del modo mock: `ana@ejemplo.com`, `luis@ejemplo.com` y `marta@ejemplo.com` / `demo1234`.
- Cliente semilla del backend real: `Cliente Demo Alfa` (Telegram vinculado).

## Recorrido G1: autenticación y permisos

1. Abrir `/login` e ingresar con el administrador.
2. Cerrar sesión y comprobar el aviso de sesión expirada al intentar entrar a una ruta privada.
3. Ingresar con `marta@ejemplo.com` y comprobar que no aparecen las secciones administrativas y que `/catalogo` redirige a acceso restringido.

## Recorrido FE-1: cotización y emisión

1. En `Cotizaciones`, crear una cotización nueva: cliente, ítem del catálogo, cantidades y notas.
2. Guardar el borrador y verificar que los totales mostrados provienen del backend/mock.
3. Emitir desde el detalle; verificar número consecutivo, estado `Emitida` y descarga del PDF.
4. En `Compartir cotización`, generar el enlace público y copiarlo. El enlace solo se muestra una vez.

## Recorrido FE-1: portal público y conversión

1. Abrir el enlace público en otra pestaña.
2. Aceptar la cotización y verificar el mensaje de confirmación.
3. Volver al detalle de la cotización, pulsar `Convertir a pedido` y verificar el pedido en `Pedidos`.

## Recorrido FE-1: Telegram (CR-012)

1. En `Clientes`, abrir `Cliente Demo Alfa` y generar el enlace de vinculación del bot.
2. En `Compartir cotización`, pulsar `Enviar por Telegram`.
3. Verificar el cartel `Telegram · verificado`. Si el cliente no está vinculado o la feature está apagada, el botón debe estar deshabilitado con el mensaje en español.

## Ejecución E2E

- Sin backend real: `npm --prefix web run test` (Vitest + MSW).
- Con backend real: `$env:E2E_BASE_URL="http://127.0.0.1:5173"; npm --prefix web run test:e2e` (la URL es del frontend, no del backend).
- Regeneración de contrato: `npm --prefix web run gen:api` (usa `docs/api/openapi.yaml` cuando el backend lo publique).

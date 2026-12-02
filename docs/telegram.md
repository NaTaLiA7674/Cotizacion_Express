# Uso de Cotización Express desde Telegram

Telegram es el punto de entrada. El bot ofrece comandos y notificaciones; la Mini App abre la aplicación completa dentro de Telegram para las tareas visuales, como administrar el negocio, clientes, catálogo y cotizaciones.

## Configuración

La Mini App necesita una URL pública HTTPS. Telegram no puede abrir una dirección local como `http://127.0.0.1:5173`.

En `.env`, configura:

```dotenv
TELEGRAM_ENABLED=true
TELEGRAM_MODE=polling
TELEGRAM_BOT_TOKEN=<token-del-bot>
TELEGRAM_BOT_USERNAME=<usuario-del-bot>
TELEGRAM_MINI_APP_URL=https://<dominio-publico>
PUBLIC_BASE_URL=https://<dominio-publico>
```

`TELEGRAM_MINI_APP_URL` debe ser el origen HTTPS de la SPA, sin rutas ni query string. `PUBLIC_BASE_URL` debe apuntar al mismo origen para que los enlaces públicos de las cotizaciones abran la aplicación web. No publiques el token del bot.

Para desarrollo local:

1. Aplica migraciones e inicia el backend:

   ```powershell
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

2. Inicia la SPA en `127.0.0.1:5173` y expón ese puerto mediante un túnel HTTPS. Antes de iniciar Vite, permite únicamente el hostname asignado al túnel:

```powershell
cd web
$env:VITE_USE_MOCKS = "false"
$env:VITE_ALLOWED_HOSTS = "<hostname-del-tunel>"
npm run dev
```

Configura la URL HTTPS del túnel en las variables anteriores y reinicia el backend para que registre el botón de menú del bot. Un túnel expone el entorno local a Internet: usa datos de prueba y no compartas su URL innecesariamente.

## Inicio de sesión y uso

1. En Telegram, abre el bot y pulsa **Iniciar**.
2. Cada empleado usa su propia cuenta de Telegram. El administrador crea cuentas de negocio desde **Usuarios**; cada administrador o vendedor abre la Mini App e inicia sesión con sus credenciales. El primer inicio vincula ese chat con su usuario interno.
3. El vendedor usa `/nueva` o la Mini App para registrar clientes y crear cotizaciones. El administrador usa `/configurar` para la configuración del negocio y `/mis_cotizaciones` para consultar la actividad; no crea cotizaciones iniciales.
4. Para vincular a un cliente, el vendedor abre su ficha en **Clientes**, genera el enlace de Telegram y se lo envía al cliente. El cliente debe abrirlo desde su propio Telegram y pulsar **Iniciar**. No se debe abrir ese enlace desde la cuenta del empleado.
5. Desde una cotización emitida, el vendedor la envía por Telegram. El bot entrega el PDF al chat de Telegram vinculado al registro del cliente, no al chat del vendedor que pulsa **Enviar**. El cliente puede responder desde los botones del mensaje y consultar el documento en el portal público.

Los reportes de métricas se consultan en la aplicación; actualmente no existe una acción para enviarlos por Telegram. Si una cotización llega a la cuenta del empleado, revisa el vínculo de Telegram del cliente: probablemente se vinculó al registro del cliente la misma cuenta del empleado.

La Mini App usa las mismas rutas y permisos del backend que la SPA. El backend sigue siendo responsable de autenticación, autorización, validación y persistencia.

Las cookies de sesión de la Mini App usan `SameSite=None; Secure` para que el flujo de autenticación también funcione cuando Telegram Web la muestra dentro de un iframe. Se mantiene la protección CSRF para las operaciones que modifican datos.

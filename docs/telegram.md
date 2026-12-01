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
2. Pulsa **Abrir Cotización Express**. La primera vez, inicia sesión con la cuenta del negocio dentro de la Mini App; ese inicio vincula la cuenta de Telegram. Las siguientes aperturas validan la identidad de Telegram y crean una sesión segura.
3. Usa el botón de menú del bot o los comandos `/nueva`, `/mis_cotizaciones` y `/configurar` para abrir la pantalla correspondiente dentro de Telegram.
4. Para vincular el chat de un cliente, abre su ficha en Clientes dentro de la Mini App y genera el enlace de Telegram. El cliente abre el enlace y pulsa **Iniciar**.
5. Desde una cotización emitida y con el cliente vinculado, envíala por Telegram. El cliente puede responder desde los botones del mensaje; también puede consultar el documento en el portal público.

La Mini App usa las mismas rutas y permisos del backend que la SPA. El backend sigue siendo responsable de autenticación, autorización, validación y persistencia.

Las cookies de sesión de la Mini App usan `SameSite=None; Secure` para que el flujo de autenticación también funcione cuando Telegram Web la muestra dentro de un iframe. Se mantiene la protección CSRF para las operaciones que modifican datos.

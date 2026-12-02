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

1. En Telegram, abre el bot y pulsa **Iniciar**. Si la cuenta no está ni ha estado vinculada a un usuario interno o cliente, el bot ofrece **Crear mi negocio**. El registro solo funciona en un chat privado y se puede cancelar con `/cancelar`.
2. El solicitante proporciona los datos del negocio y de su administrador y confirma el resumen. El negocio queda activo y se crea una cuenta `BUSINESS_ADMIN`, vinculada al Telegram que inició el registro. El correo se usa como nombre de usuario, pero no se verifica por correo; Telegram es la identidad inicial. El bot entrega un enlace de un solo uso, válido por 30 minutos, para establecer una contraseña. También se puede abrir la Mini App autenticándose con ese Telegram.
3. Las cuentas de Telegram vinculadas a usuarios internos o clientes no pueden registrar otro negocio. El alta desde el bot no crea ni concede el rol `PLATFORM_ADMIN`; la creación y suspensión global de negocios siguen reservadas a ese rol. El backend aplica los permisos y el aislamiento por negocio.
4. El administrador del negocio crea las cuentas del personal en **Usuarios** y asigna sus roles. Un empleado inicia sesión con su propio correo y contraseña y vincula su Telegram autenticado. El rol proviene de la cuenta del backend; no se selecciona ni se puede elevar desde Telegram.
5. El vendedor puede crear un borrador guiado desde el bot: elige cliente y productos, indica cantidades y confirma. Para emitirlo, editar detalles avanzados o hacer otras tareas visuales, abre el botón **Mini App**. El bot crea el borrador mediante el servicio de cotizaciones del backend.
6. Si un administrador solicita gestionar usuarios, configurar el negocio, revisar reportes o el catálogo, el bot valida su rol y abre la sección correspondiente de la Mini App. Un vendedor no recibe esas acciones administrativas.
7. Para vincular a un cliente, el vendedor abre su ficha en **Clientes**, genera el enlace de Telegram y se lo envía al cliente. El cliente debe abrirlo desde su propia cuenta de Telegram y pulsar **Iniciar**. El enlace es temporal y de un solo uso. Si el cliente solo inicia el bot sin ese enlace, no queda asociado a la ficha.
8. Desde una cotización emitida, el vendedor la envía por Telegram. El bot entrega el PDF al chat vinculado a la ficha del cliente. El cliente puede aceptar, rechazar o solicitar un ajuste desde los botones del mensaje.

Las solicitudes en lenguaje natural solo seleccionan entre intenciones y flujos permitidos. El backend vuelve a comprobar rol, tenant y estado antes de cada operación; para formularios administrativos y cotizaciones avanzadas se conserva la Mini App. Si una solicitud no se reconoce, el bot ofrece el menú en vez de ejecutar una acción especulativa.

La Mini App usa las mismas rutas y permisos del backend que la SPA. El backend sigue siendo responsable de autenticación, autorización, validación y persistencia.

Las cookies de sesión de la Mini App usan `SameSite=None; Secure` para que el flujo de autenticación también funcione cuando Telegram Web la muestra dentro de un iframe. Se mantiene la protección CSRF para las operaciones que modifican datos.

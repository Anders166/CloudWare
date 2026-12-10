# Backend de CloudWare

API REST de FastAPI conectada a SQLAlchemy. SQLite se utiliza por defecto en desarrollo (`Backend/app.db`); configura `DATABASE_URL` en `.env` para usar un motor distinto. No guardes credenciales ni claves reales en el repositorio.

## Desarrollo local en Windows

Desde PowerShell:

```powershell
Set-Location Backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Si `.env` ya existe, conserva sus valores; agrega o modifica únicamente las variables necesarias. La API y Swagger UI están disponibles en:

- API: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

Para producción, configura `SECRET_KEY` segura, `DATABASE_URL` privada y los orígenes permitidos en `CORS_ORIGINS`. `SQL_ECHO` permanece apagado por defecto para no escribir consultas con datos personales en los logs.

## API principal

Las rutas administrativas requieren un token Bearer obtenido con `POST /auth/login`. Cada operación vuelve a comprobar el permiso del usuario en el backend.

| Módulo | GET | POST | PATCH | DELETE |
|---|---|---|---|---|
| Usuarios | `/admin/users` | `/admin/users` | `/admin/users/{id}` | `/admin/users/{id}` |
| Clientes | `/admin/clients` | `/admin/clients` | `/admin/clients/{id}` | `/admin/clients/{id}` |
| Servicios | `/admin/services` | `/admin/services` | `/admin/services/{id}` | `/admin/services/{id}` |
| Productos | `/admin/products` | `/admin/products` | `/admin/products/{id}` | `/admin/products/{id}` |
| Roles | `/admin/roles` | `/admin/roles` | `/admin/roles/{id}` | `/admin/roles/{id}` |

El catálogo público no requiere autenticación y solo expone registros activos:

| Recurso | Listado | Detalle |
|---|---|---|
| Productos | `GET /catalog/products` | `GET /catalog/products/{id}` |
| Servicios | `GET /catalog/services` | `GET /catalog/services/{id}` |

El panel administrativo también permite consultar el detalle de registros activos o inactivos mediante `GET /admin/products/{id}` y `GET /admin/services/{id}`, con los permisos `products:read` y `services:read`.

Los pedidos y reportes administrativos requieren los permisos `orders:read`, `orders:update` y `reports:read`. Cada cliente autenticado consulta exclusivamente sus compras asociadas al token; las compras como invitado no aparecen en el historial del perfil.

| Operación | Endpoint | Permiso |
|---|---|---|
| Historial del cliente | `GET /payments/my-orders` | Token de usuario |
| Detalle de pedido del cliente | `GET /payments/my-orders/{reference}` | Token de usuario; solo pedidos propios |
| Buscar/listar pedidos | `GET /admin/orders` | `orders:read` |
| Consultar detalle | `GET /admin/orders/{reference}` | `orders:read` |
| Actualizar estado comercial | `PATCH /admin/orders/{reference}` | `orders:update` |
| Reporte de ventas | `GET /admin/reports/sales` | `reports:read` |

El listado administrativo admite búsqueda por referencia o datos del cliente, filtros por fechas y estados, y paginación mediante `offset` y `limit`. El reporte resume pedidos, estados de pago y ventas aprobadas por moneda y día. Los estados comerciales (`recibido`, `en_proceso`, `completado`, `cancelado`) son independientes del estado de pago; solo se procesan pedidos pagados y no se cancela un pago aprobado sin reembolso.

## API del asistente virtual

El asistente responde mediante reglas deterministas en el backend, con información activa del catálogo y preguntas frecuentes; no envía las consultas a un proveedor externo de IA.

| Operación | Endpoint | Comportamiento |
|---|---|---|
| Procesar consulta | `POST /chatbot` | Recibe `{ "question": "..." }` (máximo 500 caracteres) y devuelve texto y enlaces |
| Consultar preguntas frecuentes | `GET /chatbot/faq` | Lista pública de preguntas y respuestas |

Para consultar pedidos desde el asistente se debe enviar el token Bearer del usuario. La consulta del historial filtra por el usuario autenticado y no acepta identificadores de usuario en el cuerpo de la solicitud.

El esquema comercial conserva `payment_orders` como encabezado del pedido y añade `order_details`, `payments` y `payment_transactions` para separar líneas de catálogo, intentos de pago y transacciones del proveedor. `categorias` normaliza la clasificación de productos y servicios; `direcciones` almacena ubicaciones guardadas por usuario, mientras cada pedido conserva los datos de entrega capturados como snapshot. Al iniciar, las migraciones crean estas tablas y trasladan los snapshots de pedidos existentes sin borrar los campos de compatibilidad.

Productos y servicios guardan categoría, URL de imagen HTTPS y características; los servicios también guardan condiciones de prestación. Las páginas públicas filtran el catálogo por categoría y disponibilidad, muestran el detalle y consultan los servicios por correo. Al iniciar, el backend agrega las nuevas columnas a las bases existentes sin reemplazar los registros.

El módulo de clientes también registra una cuenta, crea su perfil y persiste la aceptación de tratamiento de datos. Servicios, productos y clientes admiten estados activos e inactivos. Las eliminaciones requieren confirmación en la interfaz; el servidor aplica las restricciones de integridad correspondientes.

Autenticación: `POST /auth/login`, `POST /auth/register`, `POST /auth/recover-password`, `POST /auth/reset-password` y `GET /auth/me`. Para habilitar la recuperación, configura `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` y `SMTP_USE_TLS` en el entorno privado del Backend. La API envía enlaces de un solo uso con expiración de 30 minutos; los tokens se almacenan como hashes.

El rol `administrador` se crea automáticamente y recibe todos los permisos. Para asignarlo a una cuenta, registra primero la cuenta y configura `ADMIN_EMAIL` con su correo en el entorno del Backend. El rol se asigna al iniciar sesión; protege esta variable y limita su valor a una cuenta de confianza.

## Pagos electrónicos con Mercado Pago

La integración usa **Mercado Pago Checkout Pro** y empieza en Sandbox (`MERCADO_PAGO_ENVIRONMENT=test`). El backend crea una referencia única, calcula el monto con los precios actuales del catálogo, guarda el pedido pendiente y solicita una preferencia de pago a Mercado Pago. El navegador recibe únicamente la URL de Checkout; el access token permanece en el backend.

Para habilitar pruebas:

1. Crea o inicia sesión en una cuenta de Mercado Pago y crea una aplicación de pruebas desde el panel de desarrolladores.
2. Copia el access token Sandbox a `Backend/.env` como `MERCADO_PAGO_ACCESS_TOKEN`.
3. Configura `MERCADO_PAGO_ENVIRONMENT=test`, `FRONTEND_BASE_URL=http://localhost:5173` y opcionalmente `MERCADO_PAGO_WEBHOOK_SECRET`.
4. Para recibir webhooks localmente usa una URL HTTPS pública y configura `MERCADO_PAGO_NOTIFICATION_URL=https://<dominio-publico>/payments/webhook`. También debes registrar ese endpoint en la aplicación de Mercado Pago.
5. Reinicia FastAPI y abre `/checkout`. La aplicación solo habilita el pago en línea si el pedido tiene precios definidos, moneda COP y no tiene costos de envío pendientes.

| Operación | Endpoint | Comportamiento |
|---|---|---|
| Crear pago | `POST /payments/checkout` | Recibe datos de contacto y referencias de catálogo; el servidor valida estado, existencias, precio y moneda, guarda el pedido y responde con `checkout_url`. |
| Detalle de pedido del cliente | `GET /payments/my-orders/{reference}` | Requiere autenticación y solo responde si el pedido pertenece al usuario de la sesión. |
| Consultar estado | `GET /payments/{reference}?transaction_id={id}` | Consulta el pago a Mercado Pago desde el servidor y contrasta referencia, monto y moneda antes de cambiar el estado local. |
| Recibir eventos | `POST /payments/webhook` | Valida el evento, consulta el pago a la API y opcionalmente verifica la firma configurada en `MERCADO_PAGO_WEBHOOK_SECRET`. |

Los estados guardados son `pendiente`, `aprobada`, `rechazada` y `cancelada`, derivados de los estados Mercado Pago `pending`, `approved`, `rejected` y otros estados terminales. La página `/pago/resultado` consulta el estado confirmado al backend. El inventario se descuenta una sola vez cuando el pago se aprueba; si las existencias ya no alcanzan, el pago permanece aprobado y la orden se marca para revisión manual. Los pedidos guardan una copia de sus ítems y precios para conservar el detalle transaccional. No se almacenan números de tarjeta, códigos de seguridad ni datos de autenticación del medio de pago.

La cuenta Sandbox y sus credenciales deben ser proporcionadas por el responsable del comercio; esta integración no crea una cuenta ni activa pagos reales. Antes de pasar a producción, usa el access token de producción, HTTPS en el frontend y el webhook, configura la URL de notificaciones de Producción y realiza pruebas aprobadas por el comercio.

Documentación oficial: [Checkout Pro](https://www.mercadopago.com.co/developers/es/docs/checkout-pro/landing), [credenciales](https://www.mercadopago.com.co/developers/es/docs/your-integrations/credentials) y [notificaciones](https://www.mercadopago.com.co/developers/es/docs/your-integrations/notifications/notification).

## Frontend y pruebas

El frontend consume estos endpoints con Fetch API a través de `src/services`. Si es necesario, define `VITE_API_URL=http://127.0.0.1:8000` en `Frontend/.env.local`.

Ejecuta las pruebas del esquema, operaciones CRUD y pagos desde `Backend`:

```powershell
python -m unittest -v test_database_schema
python -m unittest -v test_payments
python -m unittest -v test_orders
python -m unittest -v test_auth
```

Consulta el MER y las restricciones en [DATABASE.md](./DATABASE.md).

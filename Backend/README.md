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

## Pagos electrónicos con PayU

La integración usa **PayU Checkout Web** y empieza en Sandbox (`PAYU_ENVIRONMENT=test`). El backend crea una referencia única, calcula el monto con los precios actuales del catálogo y firma los campos de integridad con `PAYU_API_KEY`. El navegador recibe una URL y campos ocultos de PayU; nunca recibe la llave privada.

Para habilitar pruebas:

1. Obtén las credenciales Sandbox de tu comercio desde el panel de PayU.
2. Define `PAYU_MERCHANT_ID`, `PAYU_ACCOUNT_ID` y `PAYU_API_KEY` en `Backend/.env` con valores vacíos en el repositorio.
3. Configura `PAYU_ENVIRONMENT=test`, `FRONTEND_BASE_URL=http://localhost:5173` y opcionalmente `PAYU_CONFIRMATION_URL`.
4. Para recibir confirmaciones usa una URL HTTPS pública y configura `PAYU_CONFIRMATION_URL=https://<dominio-publico>/payments/webhook` en PayU.
5. Reinicia FastAPI y abre `/checkout`. La aplicación solo habilita el pago en línea si el pedido tiene precios definidos, moneda COP y no tiene costos de envío pendientes.

| Operación | Endpoint | Comportamiento |
|---|---|---|
| Crear pago | `POST /payments/checkout` | Recibe datos de contacto y referencias de catálogo; el servidor valida estado, existencias, precio y moneda, guarda el pedido y responde con `checkout_url`. |
| Detalle de pedido del cliente | `GET /payments/my-orders/{reference}` | Requiere autenticación y solo responde si el pedido pertenece al usuario de la sesión. |
| Consultar estado | `GET /payments/{reference}` | Contrasta el estado local y, cuando recibe el retorno firmado de PayU, valida su firma, referencia, monto y moneda. |
| Recibir confirmaciones | `POST /payments/webhook` | Valida la firma MD5 de integridad de PayU y actualiza el pedido por server-to-server. |

Los estados guardados son `pendiente`, `aprobada`, `rechazada` y `cancelada`, derivados de los estados PayU 4, 6, 5, 7 y 12. La confirmación y el inventario se procesan únicamente con resultados validados por el backend. La página `/pago/resultado` no modifica el pago por sí sola. Los pedidos guardan una copia de sus ítems y precios para conservar el detalle transaccional. No se almacenan números de tarjeta, códigos de seguridad ni datos de autenticación del medio de pago.

La cuenta Sandbox y sus credenciales deben ser proporcionadas por el responsable del comercio; esta integración no crea una cuenta ni activa pagos reales. Antes de producción, cambia `PAYU_ENVIRONMENT=production`, usa HTTPS en frontend y confirmación, reemplaza las credenciales por las de producción y realiza pruebas aprobadas por el comercio.

Documentación oficial de PayU: [Checkout Web](https://developers.payulatam.com/latam/es/docs/integrations/webcheckout-integration.html), [firmas de integridad](https://developers.payulatam.com/latam/es/docs/integrations/webcheckout-integration/signature.html) y [confirmaciones](https://developers.payulatam.com/latam/es/docs/integrations/webcheckout-integration/confirmation-page.html).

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

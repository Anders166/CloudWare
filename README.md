# CloudWare

Aplicación de comercio electrónico para CloudWare con catálogo de productos y servicios, carrito, checkout, pagos PayU Sandbox, gestión administrativa de pedidos y asistente virtual. Incluye paneles con navegación común para administración, empleados y clientes, con opciones limitadas según los permisos de cada rol. El proyecto separa la interfaz React del API FastAPI.

## Tecnologías

- **Frontend:** React, Vite, React Router y Tailwind CSS.
- **Backend:** Python, FastAPI, SQLAlchemy y Pydantic.
- **Base de datos:** SQLite para desarrollo; SQLAlchemy permite configurar otro motor compatible.
- **Pagos:** PayU Checkout Web en ambiente Sandbox.

## Estructura

```text
Backend/   API REST, modelos, rutas, migraciones y pruebas
Frontend/  Aplicación React/Vite
```

La documentación detallada del API, el esquema de datos y la integración de pagos se encuentra en [Backend/README.md](Backend/README.md) y [Backend/DATABASE.md](Backend/DATABASE.md).

## Requisitos

- Node.js y npm.
- Python 3.10 o posterior.
- Git.

## Instalación y ejecución en Windows

Abre dos terminales desde la carpeta del proyecto.

### Backend

```powershell
Set-Location Backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edita `Backend/.env` y configura al menos `SECRET_KEY`. Para generar una clave de desarrollo:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Inicia FastAPI:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

La documentación interactiva de Swagger estará en <http://127.0.0.1:8000/docs>.

### Frontend

```powershell
Set-Location Frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Vite muestra la dirección local al iniciar (normalmente <http://localhost:5173>). `VITE_API_URL` debe apuntar al Backend, por defecto `http://127.0.0.1:8000`.

## Variables de entorno

Las plantillas sin credenciales están en `Backend/.env.example` y `Frontend/.env.example`. No subas los archivos `.env` ni `.env.local`.

| Variable | Uso |
|---|---|
| `DATABASE_URL` | Conexión a la base de datos. Si está vacía, se usa SQLite local. |
| `SECRET_KEY` | Secreto para firmar tokens de sesión; usa una clave robusta y privada. |
| `ALGORITHM` | Algoritmo JWT; por defecto `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Duración del token de acceso. |
| `ADMIN_EMAIL` | Correo para habilitar el rol administrador configurado. |
| `CORS_ORIGINS` | Orígenes del Frontend permitidos por el Backend. |
| `SQL_ECHO` | Activa o desactiva el registro de consultas SQL. |
| `SMTP_HOST`, `SMTP_PORT` | Servidor y puerto SMTP para enviar los enlaces de recuperación. |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | Credenciales SMTP del Backend; se configuran juntas y nunca en el Frontend. |
| `SMTP_FROM_EMAIL` | Dirección remitente de los correos de recuperación. |
| `SMTP_USE_TLS` | Usa STARTTLS en SMTP; habilitado por defecto. |
| `PAYU_ENVIRONMENT` | Ambiente: `test` para Sandbox o `production`. |
| `PAYU_MERCHANT_ID` | Identificador de comercio PayU; mantener solo en el Backend. |
| `PAYU_ACCOUNT_ID` | Identificador de cuenta PayU de Colombia. |
| `PAYU_API_KEY` | Llave privada utilizada para firmar Checkout Web y validar confirmaciones. |
| `PAYU_API_LOGIN` | Login opcional reservado para integraciones API futuras. |
| `PAYU_CONFIRMATION_URL` | URL pública HTTPS para la confirmación server-to-server de PayU. |
| `FRONTEND_BASE_URL` | URL a la que PayU retorna después del pago. |
| `VITE_API_URL` | URL base del API consumida por React. |

Para pagos Sandbox se necesitan las credenciales de prueba de PayU. No incluyas credenciales reales en el código, en el Frontend ni en commits; en este proyecto las variables quedan vacías.

## Despliegue de prueba en Render

El archivo `render.yaml` define un Blueprint con el frontend estático de Vite, el API FastAPI y una base de datos PostgreSQL, todos en el plan gratuito. Desde el dashboard de Render, conecta este repositorio y sincroniza el Blueprint para crear los servicios. Render completará `VITE_API_URL`, `FRONTEND_BASE_URL`, `CORS_ORIGINS`, `DATABASE_URL` y `SECRET_KEY` mediante referencias entre servicios o valores generados; no copies credenciales al repositorio.

El rol `administrador` se crea automáticamente y recibe todos los permisos. Para habilitar una cuenta de confianza, regístrala y configura `ADMIN_EMAIL` con ese correo en el servicio API de Render; la asignación del rol se realiza al iniciar sesión. Para recuperar contraseñas, configura en el mismo servicio `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` y `SMTP_FROM_EMAIL` (con `SMTP_USE_TLS=true`). Los enlaces son de un solo uso y expiran en 30 minutos. No guardes credenciales SMTP en Git ni en el servicio estático.

Esta configuración es solo para demostración: los servicios web gratuitos se suspenden tras 15 minutos sin tráfico y la base de datos PostgreSQL gratuita expira a los 30 días; el límite gratuito de almacenamiento de la base es 1 GB. No almacenes información real de clientes ni pedidos. Para producción, cambia a una base persistente de pago, configura un dominio y credenciales de correo y PayU Sandbox/producción de forma segura, y provisiona el acceso administrativo con un procedimiento verificado.

## Verificaciones

Desde `Backend`:

```powershell
python -m unittest -v test_auth test_chatbot test_orders test_database_schema test_payments
```

Desde `Frontend`:

```powershell
npm run lint
npm run build
```

# CloudWare

Sitio web hecho con React + Vite, React Router DOM y Tailwind CSS 4.

```bash
npm install
npm run dev
```

## Estructura

```
src/
├── assets/images/   Imágenes y logo
├── components/      Public, auth, and administrative UI
├── context/         Authentication, session, and shopping-cart state
├── data/            slides.js (datos del carrusel)
├── pages/           Public pages, auth forms, and admin modules
├── services/        API clients
├── utils/           Shared validation
├── App.jsx          Rutas
├── main.jsx         Punto de entrada
└── index.css        Tailwind CSS y estilos base
```

Rutas públicas: `/`, `/productos`, `/productos/:productId`, `/servicios`, `/servicios/:serviceId`, `/carrito`, `/checkout`, `/pago/resultado`, `/nosotros`, `/contacto`, `/login`, `/registro` y `/recuperar-contrasena`. El catálogo consume los endpoints públicos `/catalog/products` y `/catalog/services`; el carrito guarda productos y servicios en el navegador y verifica su disponibilidad con el backend. Checkout calcula el monto definitivo desde el backend y redirige a Mercado Pago Checkout Pro cuando el pedido está definido en COP y no tiene costos pendientes. `/pago/resultado` consulta el estado de la transacción al backend; no confía en los parámetros de retorno del navegador. Las credenciales y la configuración del webhook se documentan en [Backend/README.md](../Backend/README.md). La ruta `/cuenta` requiere una sesión activa. El panel separado de la interfaz pública se encuentra en `/admin` y muestra únicamente las secciones autorizadas.

El asistente virtual flotante está disponible en las rutas del sitio, incluidas las páginas administrativas. Usa respuestas deterministas en React (sin enviar conversaciones a un proveedor externo), consulta los catálogos públicos para responder sobre productos y servicios, y permite revisar pedidos únicamente desde una sesión autenticada mediante el endpoint privado de historial. También ofrece accesos rápidos a compra, contacto, horarios y ubicación; las preguntas no reconocidas reciben una respuesta de ayuda.

Tailwind se integra con el plugin oficial de Vite (`@tailwindcss/vite`). Las clases utilitarias se compilan durante `npm run dev` y `npm run build`.

## Autenticación

El frontend consume `POST /auth/login`, `POST /auth/register`, `POST /auth/recover-password` y `GET /auth/me` en el backend. Configura la URL base en `Frontend/.env.local` con `VITE_API_URL=http://127.0.0.1:8000` si el backend se ejecuta en otra dirección. La sesión se conserva en `sessionStorage` o `localStorage` según la opción «No cerrar sesión».

En desarrollo, el backend genera una clave JWT temporal si `SECRET_KEY` no está definida. Configura una clave privada en el entorno del servidor antes de desplegar; el backend exige `SECRET_KEY` cuando `ENVIRONMENT=production`. Las cuentas y los roles inactivos no pueden iniciar sesión.

## Panel administrativo

El panel cuenta con resumen, gestión de usuarios, clientes, servicios, productos y roles/permisos. Los roles `administrador`, `empleado` y `cliente` se crean si todavía no existen; las cuentas públicas nuevas reciben el rol `cliente`. Las tablas se inicializan al iniciar el backend y las asignaciones de permisos se migran conservando los valores existentes.

Para aprovisionar el primer administrador, registra primero la cuenta que debe recibir acceso y configura su correo en `ADMIN_EMAIL` dentro del archivo privado `Backend/.env`. Al autenticarse correctamente, esa cuenta recibe el rol `administrador`. Reinicia el backend tras cambiar la configuración. No incluyas `Backend/.env` ni credenciales en el repositorio. La plantilla `Backend/.env.example` contiene la variable vacía.

Las operaciones administrativas están protegidas en el backend mediante permisos de módulo y operación (`users:*`, `clients:*`, `services:*`, `products:*`, `users:assign_role`, `roles:*`, `permissions:manage` y `dashboard:read`); la interfaz oculta las opciones no autorizadas, pero la autorización efectiva siempre se comprueba en la API. Los roles administrador tienen acceso completo. Los roles protegidos no se pueden eliminar ni desactivar, no se puede retirar el último administrador activo, y las eliminaciones piden confirmación. Un rol asignado a usuarios no se puede eliminar.

El backend, sus comandos de desarrollo, endpoints REST, códigos HTTP y documentación Swagger se describen en [Backend/README.md](../Backend/README.md); el modelo entidad-relación se encuentra en [Backend/DATABASE.md](../Backend/DATABASE.md).

Los permisos pueden administrarse desde la sección Roles y permisos. Los permisos `permissions:manage` solo pueden asignarse desde una sesión de administrador. Las cuentas antiguas con el rol `usuario` permanecen intactas; se pueden migrar a `cliente` desde la gestión de usuarios.

La vista de recuperación valida el correo y envía la solicitud a `POST /auth/recover-password`. El backend responde `501` hasta que se configure un proveedor de correo y un flujo seguro de tokens de recuperación; el frontend comunica ese error sin afirmar que se envió un correo.

El registro exige el consentimiento de tratamiento de datos y el backend guarda la aceptación con su fecha en `aceptaciones_tratamiento_datos`.

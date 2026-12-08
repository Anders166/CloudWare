# Diseño de la base de datos

## Motor y configuración

El proyecto utiliza una base de datos relacional mediante SQLAlchemy. SQLite es el motor predeterminado para desarrollo local: no requiere un servicio adicional y ya es compatible con el backend. `DATABASE_URL` permite conectar otro motor compatible; el entorno incluye el controlador PyMySQL para MySQL.

Configura `DATABASE_URL` únicamente en el entorno privado del servidor. Ejemplo de formato para MySQL:

```text
mysql+pymysql://<usuario>:<clave>@<host>:3306/<base>?charset=utf8mb4
```

El backend crea las tablas que falten al iniciar, conserva los registros existentes y aplica migraciones aditivas para permisos, categorías y comercio electrónico. Los pedidos existentes se migran desde su snapshot JSON a detalles y pagos normalizados, sin eliminar el snapshot de compatibilidad. En SQLite las claves foráneas se activan explícitamente. Los cambios estructurales adicionales deben incorporarse mediante migraciones antes de desplegar.

## Modelo entidad-relación

```mermaid
erDiagram
    ROLES ||--o{ USUARIOS : asigna
    ROLES ||--o{ ROLES_PERMISOS : concede
    PERMISOS ||--o{ ROLES_PERMISOS : incluye
    USUARIOS ||--o| CLIENTES : extiende
    USUARIOS ||--o{ ACEPTACIONES_TRATAMIENTO_DATOS : registra
    USUARIOS ||--o{ DIRECCIONES : guarda
    USUARIOS o|--o{ PAYMENT_ORDERS : realiza
    DIRECCIONES o|--o{ PAYMENT_ORDERS : entrega
    CATEGORIAS o|--o{ PRODUCTOS : clasifica
    CATEGORIAS o|--o{ SERVICIOS : clasifica
    PAYMENT_ORDERS ||--o{ ORDER_DETAILS : contiene
    PAYMENT_ORDERS ||--o{ PAYMENTS : recibe
    PAYMENTS ||--o{ PAYMENT_TRANSACTIONS : registra
    PRODUCTOS o|--o{ ORDER_DETAILS : referencia
    SERVICIOS o|--o{ ORDER_DETAILS : referencia

    ROLES {
        int id_rol PK
        string nombre UK
        string descripcion
        string estado
        datetime fecha_creacion
    }
    PERMISOS {
        string codigo PK
        string descripcion
    }
    ROLES_PERMISOS {
        int id_rol_permiso PK
        int id_rol FK
        string permiso FK
    }
    USUARIOS {
        int id_usuario PK
        int id_rol FK
        string nombres
        string apellidos
        string tipo_documento
        string numero_documento UK
        string email UK
        string password
        string estado
    }
    CLIENTES {
        int id_cliente PK
        int id_usuario FK
        string tipo_cliente
        string razon_social
        string estado
    }
    CATEGORIAS {
        int id_categoria PK
        string nombre
        string tipo
        string estado
    }
    DIRECCIONES {
        int id_direccion PK
        int id_usuario FK
        string alias
        string direccion
        string ciudad
        string departamento
        string codigo_postal
        string pais
        boolean es_predeterminada
        string estado
    }
    ACEPTACIONES_TRATAMIENTO_DATOS {
        int id_aceptacion PK
        int id_usuario FK
        boolean aceptada
        datetime fecha_aceptacion
    }
    SERVICIOS {
        int id_servicio PK
        string codigo UK
        string nombre UK
        string categoria
        string imagen_url
        text caracteristicas
        text condiciones
        decimal precio_base
        string moneda
        string estado
    }
    PRODUCTOS {
        int id_producto PK
        string codigo UK
        string nombre
        string categoria
        string imagen_url
        text caracteristicas
        decimal precio
        int existencias
        string estado
    }
    PAYMENT_ORDERS {
        int id_payment_order PK
        string reference UK
        int id_usuario FK
        int id_direccion FK
        string idempotency_key UK
        string request_fingerprint
        int amount_in_cents
        string currency
        string status "estado de pago"
        string order_status "estado comercial"
        string customer_email
        string direccion_entrega
        string ciudad_entrega
        string departamento_entrega
        text items_json
        string wompi_transaction_id UK
        boolean inventory_applied
        datetime fecha_creacion
    }
    ORDER_DETAILS {
        int id_order_detail PK
        int id_payment_order FK
        int id_producto FK
        int id_servicio FK
        string item_type
        int item_id_snapshot
        string item_code
        string item_name
        int quantity
        int unit_price_in_cents
        int line_total_in_cents
    }
    PAYMENTS {
        int id_payment PK
        int id_payment_order FK
        string provider
        string idempotency_key
        int amount_in_cents
        string currency
        string status
    }
    PAYMENT_TRANSACTIONS {
        int id_payment_transaction PK
        int id_payment FK
        string provider_transaction_id UK
        string status
        int amount_in_cents
        string currency
    }
```

`payment_orders` funciona como encabezado del pedido: conserva una relación opcional con el usuario y la dirección guardada, datos de contacto y entrega como snapshot, referencia, totales y estados comerciales y de pago. La relación opcional con el usuario mantiene los pedidos de invitados y se elimina con `SET NULL`; el cliente consulta únicamente pedidos cuyo `id_usuario` coincide con su identidad autenticada.

`order_details` normaliza los productos y servicios comprados con cantidades y precios unitarios/totales al momento de la compra. Conserva nombre, código e identificador de catálogo como snapshot; las referencias al producto o servicio pueden quedar nulas si ese registro se elimina, sin perder el detalle del pedido. `payments` representa el intento de pago asociado al pedido y `payment_transactions` registra la transacción del proveedor y su estado. Se mantienen `items_json` y algunos campos de estado en `payment_orders` para compatibilidad con el flujo existente; los datos de tarjeta no se guardan.

`categorias` clasifica productos y servicios por separado, con nombre único dentro de cada tipo. Se conserva el campo de texto `categoria` en los catálogos para compatibilidad con la API existente, mientras que `id_categoria` aporta la relación normalizada. `direcciones` almacena direcciones opcionales por usuario; el pedido conserva los datos de entrega capturados como snapshot para no depender de cambios posteriores en la dirección guardada.

## Entidades, integridad y estados

- **roles / permisos / roles_permisos:** relación muchos-a-muchos. El código de permiso es clave primaria y clave foránea natural; la pareja `(id_rol, permiso)` es única. Las eliminaciones de roles o permisos eliminan sus asignaciones.
- **usuarios:** conserva los datos de cuenta y contacto; el correo y el número de documento son únicos. `id_rol` es obligatorio y referencia un rol existente.
- **clientes:** perfil complementario uno-a-uno con `usuarios`. No duplica nombre, correo, documento ni teléfono. Guarda información propia del cliente y solo admite tipo `persona` o `empresa` y estado `activo` o `inactivo`. El registro de usuarios con rol cliente crea el perfil automáticamente.
- **aceptaciones_tratamiento_datos:** conserva cada aceptación con marca de tiempo y referencia al usuario.
- **servicios:** catálogo de servicios de software; código y nombre únicos. Incluye categoría, imagen, características y condiciones de prestación. El precio base puede ser nulo cuando se cotiza a medida, pero nunca negativo.
- **categorias:** clasificación normalizada de producto o servicio. `(tipo, nombre)` es único y solo admite los tipos `producto` y `servicio`.
- **direcciones:** direcciones guardadas por usuario con ciudad, departamento, país, indicador de predeterminada y estado activo/inactivo. El borrado del usuario elimina sus direcciones.
- **productos:** catálogo de productos con código único, categoría, imagen, características, precio y existencias no negativos. La relación con categoría es opcional para conservar registros históricos o importados.
- **payment_orders:** encabezado del pedido creado antes de redirigir a Wompi. Su referencia es única; el monto se expresa en centavos COP y el estado de pago solo admite `pendiente`, `aprobada`, `rechazada` o `cancelada`. El estado comercial admite `recibido`, `en_proceso`, `completado` o `cancelado` y permanece separado del pago. La respuesta del navegador no determina el estado: se verifica desde el servidor mediante la API de Wompi y eventos firmados. El inventario se descuenta una sola vez cuando se confirma un pago aprobado.
- **order_details:** líneas del pedido con tipo de artículo, referencias opcionales al catálogo y snapshots de código, nombre, cantidad y precios. El borrado del pedido elimina sus detalles; borrar un producto o servicio solo elimina la referencia, no el snapshot.
- **payments / payment_transactions:** el pago pertenece a un pedido y registra proveedor, idempotencia, monto, moneda y estado; cada transacción externa se vincula a un pago y tiene identificador de proveedor único. Al eliminar el pedido se eliminan sus pagos y transacciones relacionadas.
- Los catálogos de servicios y productos, así como los perfiles de cliente, tienen estado activo/inactivo para conservar historial sin ofrecer registros deshabilitados.

## Protección de datos

- Las contraseñas se guardan como hashes; nunca se persiste la contraseña original.
- `SQL_ECHO` está desactivado por defecto para evitar registrar consultas y datos personales en los logs.
- Mantén `.env`, la URL de conexión y las copias de seguridad fuera del control de versiones; restringe el acceso al archivo SQLite o al usuario de base de datos.
- Usa TLS en conexiones remotas, copias de seguridad cifradas y una clave `SECRET_KEY` privada en producción. No almacenes datos de pago sensibles en estas tablas.

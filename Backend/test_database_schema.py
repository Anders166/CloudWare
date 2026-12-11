import unittest
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import create_engine, create_mock_engine, event, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import (
    Base,
    ensure_catalog_schema,
    ensure_ecommerce_schema,
    ensure_payment_order_schema,
    ensure_role_permission_foreign_key,
    normalize_database_url,
)
from app.dependencies import require_permission
from app.models import (
    Categoria,
    Cliente,
    Direccion,
    Payment,
    PaymentOrder,
    PaymentTransaction,
    Permiso,
    Producto,
    Rol,
    RolPermiso,
    Servicio,
    Usuario,
)
from app.routes.catalogs import (
    ClientCreate,
    ClientUpdate,
    ProductCreate,
    ProductUpdate,
    ServiceCreate,
    ServiceUpdate,
    create_client,
    create_product,
    create_service,
    delete_client,
    delete_product,
    delete_service,
    get_product_detail,
    get_public_product,
    get_public_service,
    get_service_detail,
    list_clients,
    list_products,
    list_public_products,
    list_public_services,
    list_services,
    update_client,
    update_product,
    update_service,
)


class DatabaseSchemaTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def test_normalize_postgres_urls_for_psycopg(self):
        self.assertEqual(
            normalize_database_url("postgres://user:pass@host/db"),
            "postgresql+psycopg://user:pass@host/db",
        )
        self.assertEqual(
            normalize_database_url("postgresql://user:pass@host/db"),
            "postgresql+psycopg://user:pass@host/db",
        )
        self.assertEqual(
            normalize_database_url("sqlite:///./app.db"),
            "sqlite:///./app.db",
        )

    def test_postgres_metadata_avoids_native_enum_types(self):
        statements = []
        engine = create_mock_engine(
            "postgresql+psycopg://",
            lambda statement, *args, **kwargs: statements.append(str(statement)),
        )

        Base.metadata.create_all(engine)

        enum_statements = [
            statement
            for statement in statements
            if statement.startswith("CREATE TYPE ")
        ]
        self.assertEqual(enum_statements, [])

    def test_schema_has_business_and_access_control_tables(self):
        tables = set(inspect(self.engine).get_table_names())
        self.assertTrue(
            {
                "usuarios",
                "roles",
                "permisos",
                "rol_permisos",
                "clientes",
                "servicios",
                "productos",
                "categorias",
                "direcciones",
                "payment_orders",
                "order_details",
                "payments",
                "payment_transactions",
                "aceptaciones_tratamiento_datos",
            }.issubset(tables)
        )

    def test_role_permission_rejects_unknown_permission_code(self):
        role = Rol(nombre="cliente", estado="activo")
        self.session.add(role)
        self.session.flush()
        self.session.add(RolPermiso(id_rol=role.id_rol, permiso="permissions:unknown"))

        with self.assertRaises(IntegrityError):
            self.session.commit()

    def test_catalog_permissions_are_enforced_by_backend_dependencies(self):
        role = Rol(nombre="empleado", estado="activo")
        self.session.add_all(
            [
                role,
                Permiso(codigo="services:read", descripcion="Consultar servicios"),
            ]
        )
        self.session.flush()
        self.session.add(RolPermiso(id_rol=role.id_rol, permiso="services:read"))
        self.session.commit()
        actor = {"id_usuario": 1, "id_rol": role.id_rol, "rol": "empleado"}

        self.assertEqual(
            require_permission("services:read")(user=actor, db=self.session),
            actor,
        )
        with self.assertRaises(HTTPException) as denied:
            require_permission("services:delete")(user=actor, db=self.session)
        self.assertEqual(denied.exception.status_code, 403)

    def test_catalogs_enforce_price_and_stock_constraints(self):
        self.session.add(
            Servicio(codigo="SVC-01", nombre="Diseño web", precio_base=Decimal("-1"))
        )
        with self.assertRaises(IntegrityError):
            self.session.commit()
        self.session.rollback()

        self.session.add(
            Producto(
                codigo="PRD-01",
                nombre="Licencia",
                precio=Decimal("20.00"),
                existencias=-1,
            )
        )
        with self.assertRaises(IntegrityError):
            self.session.commit()

    def test_customer_profile_is_one_to_one_and_deletes_with_its_user(self):
        role = Rol(nombre="cliente", estado="activo")
        self.session.add(role)
        self.session.flush()
        user = Usuario(
            id_rol=role.id_rol,
            nombres="Ana",
            apellidos="Prueba",
            tipo_documento="CC",
            numero_documento="12345678",
            email="ana@example.com",
            password="hashed-password",
            cliente=Cliente(),
            direcciones=[
                Direccion(
                    alias="Casa",
                    direccion="Calle 123",
                    ciudad="Medellín",
                    departamento="Antioquia",
                )
            ],
        )
        self.session.add(user)
        self.session.commit()

        self.session.add(Cliente(id_usuario=user.id_usuario))
        with self.assertRaises(IntegrityError):
            self.session.commit()
        self.session.rollback()

        self.session.delete(user)
        self.session.commit()
        self.assertEqual(self.session.query(Cliente).count(), 0)
        self.assertEqual(self.session.query(Direccion).count(), 0)

    def test_product_and_service_categories_are_normalized_by_type(self):
        first_product = create_product(
            ProductCreate(
                codigo="LIC-CAT-01",
                nombre="Licencia categoría",
                categoria="Software",
                precio=Decimal("1000"),
                existencias=1,
            ),
            self.session,
            None,
        )
        service = create_service(
            ServiceCreate(
                codigo="SVC-CAT-01",
                nombre="Servicio categoría",
                categoria="Software",
            ),
            self.session,
            None,
        )
        second_product = create_product(
            ProductCreate(
                codigo="LIC-CAT-02",
                nombre="Otra licencia",
                categoria="Software",
                precio=Decimal("2000"),
                existencias=1,
            ),
            self.session,
            None,
        )

        self.assertNotEqual(first_product["id_categoria"], service["id_categoria"])
        self.assertEqual(first_product["id_categoria"], second_product["id_categoria"])
        self.assertEqual(
            self.session.query(Categoria).filter(Categoria.tipo == "producto").count(),
            1,
        )
        self.assertEqual(
            self.session.query(Categoria).filter(Categoria.tipo == "servicio").count(),
            1,
        )

    def test_service_and_product_endpoints_support_create_update_delete(self):
        service = create_service(
            ServiceCreate(
                codigo="WEB-01",
                nombre="Desarrollo web",
                precio_base=Decimal("1250000.00"),
            ),
            self.session,
            None,
        )
        self.assertEqual(service["codigo"], "WEB-01")
        self.assertEqual(len(list_services(self.session, None)), 1)
        service = update_service(
            service["id_servicio"],
            ServiceUpdate(estado="inactivo", precio_base=None),
            self.session,
            None,
        )
        self.assertEqual(service["estado"], "inactivo")
        self.assertIsNone(service["precio_base"])
        self.assertEqual(
            delete_service(service["id_servicio"], self.session, None)["message"],
            "El servicio fue eliminado correctamente.",
        )

        product = create_product(
            ProductCreate(
                codigo="LIC-01",
                nombre="Licencia",
                precio=Decimal("50000"),
                existencias=4,
            ),
            self.session,
            None,
        )
        product = update_product(
            product["id_producto"],
            ProductUpdate(existencias=3),
            self.session,
            None,
        )
        self.assertEqual(len(list_products(self.session, None)), 1)
        self.assertEqual(product["existencias"], 3)
        self.assertEqual(
            delete_product(product["id_producto"], self.session, None)["message"],
            "El producto fue eliminado correctamente.",
        )

    def test_public_catalog_returns_only_active_items_and_hides_inactive_details(self):
        active_product = create_product(
            ProductCreate(
                codigo="LIC-PUB",
                nombre="Licencia pública",
                descripcion="Herramienta digital",
                categoria="Productividad",
                caracteristicas="Acceso web\nActualizaciones incluidas",
                imagen_url="https://example.com/licencia.webp",
                precio=Decimal("25000"),
                existencias=2,
            ),
            self.session,
            None,
        )
        inactive_product = create_product(
            ProductCreate(
                codigo="LIC-PRIV",
                nombre="Licencia privada",
                precio=Decimal("10000"),
                existencias=1,
                estado="inactivo",
            ),
            self.session,
            None,
        )
        active_service = create_service(
            ServiceCreate(
                codigo="UX-PUB",
                nombre="Diseño de experiencia",
                categoria="Diseño",
                caracteristicas="Investigación\nPrototipo",
                condiciones="Se cotiza según alcance",
            ),
            self.session,
            None,
        )
        inactive_service = create_service(
            ServiceCreate(
                codigo="UX-PRIV",
                nombre="Servicio privado",
                estado="inactivo",
            ),
            self.session,
            None,
        )

        products = list_public_products(self.session)
        services = list_public_services(self.session)
        self.assertEqual([product["id_producto"] for product in products], [active_product["id_producto"]])
        self.assertEqual(products[0]["categoria"], "Productividad")
        self.assertEqual(products[0]["caracteristicas"], "Acceso web\nActualizaciones incluidas")
        self.assertEqual([service["id_servicio"] for service in services], [active_service["id_servicio"]])
        self.assertEqual(services[0]["condiciones"], "Se cotiza según alcance")
        self.assertEqual(get_public_product(active_product["id_producto"], self.session)["nombre"], "Licencia pública")
        self.assertEqual(get_public_service(active_service["id_servicio"], self.session)["nombre"], "Diseño de experiencia")

        with self.assertRaises(HTTPException) as hidden_product:
            get_public_product(inactive_product["id_producto"], self.session)
        self.assertEqual(hidden_product.exception.status_code, 404)
        with self.assertRaises(HTTPException) as hidden_service:
            get_public_service(inactive_service["id_servicio"], self.session)
        self.assertEqual(hidden_service.exception.status_code, 404)
        actor = {"id_usuario": 1, "id_rol": 1, "rol": "administrador"}
        self.assertEqual(
            get_product_detail(inactive_product["id_producto"], self.session, actor)["estado"],
            "inactivo",
        )
        self.assertEqual(
            get_service_detail(inactive_service["id_servicio"], self.session, actor)["estado"],
            "inactivo",
        )

        updated_product = update_product(
            active_product["id_producto"],
            ProductUpdate(imagen_url=None, caracteristicas=None),
            self.session,
            None,
        )
        updated_service = update_service(
            active_service["id_servicio"],
            ServiceUpdate(imagen_url=None, caracteristicas=None, condiciones=None),
            self.session,
            None,
        )
        self.assertIsNone(updated_product["imagen_url"])
        self.assertIsNone(updated_service["condiciones"])

    def test_catalog_image_urls_must_use_https(self):
        with self.assertRaises(ValueError):
            ProductCreate(
                codigo="LIC-HTTP",
                nombre="Imagen no segura",
                imagen_url="http://example.com/image.jpg",
                precio=Decimal("1"),
            )

    def test_catalog_schema_migration_adds_optional_details_and_is_repeatable(self):
        legacy_engine = create_engine("sqlite:///:memory:")
        with legacy_engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE TABLE categorias (
                    id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre VARCHAR(80) NOT NULL,
                    tipo VARCHAR(20) NOT NULL,
                    descripcion VARCHAR(255),
                    estado VARCHAR(10) NOT NULL DEFAULT 'activo',
                    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT uq_categorias_tipo_nombre UNIQUE (tipo, nombre)
                )
                """
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE productos (
                    id_producto INTEGER PRIMARY KEY,
                    codigo VARCHAR(40) NOT NULL,
                    nombre VARCHAR(120) NOT NULL,
                    descripcion TEXT,
                    precio NUMERIC(12, 2) NOT NULL,
                    moneda VARCHAR(3) NOT NULL,
                    existencias INTEGER NOT NULL,
                    estado VARCHAR(10) NOT NULL
                )
                """
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE servicios (
                    id_servicio INTEGER PRIMARY KEY,
                    codigo VARCHAR(40) NOT NULL,
                    nombre VARCHAR(120) NOT NULL,
                    descripcion TEXT,
                    precio_base NUMERIC(12, 2),
                    moneda VARCHAR(3) NOT NULL,
                    estado VARCHAR(10) NOT NULL
                )
                """
            )
            connection.exec_driver_sql(
                """
                INSERT INTO productos
                    (id_producto, codigo, nombre, precio, moneda, existencias, estado)
                VALUES (1, 'LEGACY', 'Producto antiguo', 10, 'COP', 1, 'activo')
                """
            )
            connection.exec_driver_sql(
                """
                INSERT INTO servicios
                    (id_servicio, codigo, nombre, moneda, estado)
                VALUES (1, 'LEGACY-SVC', 'Servicio antiguo', 'COP', 'activo')
                """
            )

        try:
            ensure_catalog_schema(legacy_engine)
            ensure_catalog_schema(legacy_engine)
            with legacy_engine.connect() as connection:
                product = connection.exec_driver_sql(
                    "SELECT categoria, imagen_url, caracteristicas, id_categoria "
                    "FROM productos WHERE id_producto = 1"
                ).one()
                category = connection.exec_driver_sql(
                    "SELECT nombre, tipo FROM categorias WHERE id_categoria = ?",
                    (product.id_categoria,),
                ).one()
                service_category = connection.exec_driver_sql(
                    """
                    SELECT c.nombre, c.tipo
                    FROM servicios s
                    JOIN categorias c ON c.id_categoria = s.id_categoria
                    WHERE s.id_servicio = 1
                    """
                ).one()
                service_columns = {
                    column["name"] for column in inspect(legacy_engine).get_columns("servicios")
                }
            self.assertEqual(product[:3], ("Software", None, None))
            self.assertEqual(category, ("Software", "producto"))
            self.assertEqual(service_category, ("Servicios digitales", "servicio"))
            self.assertTrue({
                "categoria",
                "id_categoria",
                "imagen_url",
                "caracteristicas",
                "condiciones",
            }.issubset(service_columns))
        finally:
            legacy_engine.dispose()

    def test_payment_order_schema_migration_adds_owner_and_order_status(self):
        legacy_engine = create_engine("sqlite:///:memory:")
        with legacy_engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE usuarios (id_usuario INTEGER PRIMARY KEY)"
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE payment_orders (
                    id_payment_order INTEGER PRIMARY KEY,
                    reference VARCHAR(80) NOT NULL UNIQUE,
                    idempotency_key VARCHAR(64) NOT NULL UNIQUE,
                    request_fingerprint VARCHAR(64) NOT NULL,
                    amount_in_cents INTEGER NOT NULL,
                    currency VARCHAR(3) NOT NULL,
                    status VARCHAR(12) NOT NULL,
                    customer_name VARCHAR(100) NOT NULL,
                    customer_email VARCHAR(150) NOT NULL,
                    customer_phone VARCHAR(30) NOT NULL,
                    items_json TEXT NOT NULL,
                    environment VARCHAR(8) NOT NULL,
                    provider_transaction_id VARCHAR(100),
                    inventory_applied BOOLEAN NOT NULL DEFAULT 0,
                    inventory_issue BOOLEAN NOT NULL DEFAULT 0,
                    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.exec_driver_sql(
                """
                INSERT INTO payment_orders (
                    id_payment_order, reference, idempotency_key, request_fingerprint,
                    amount_in_cents, currency, status, customer_name, customer_email,
                    customer_phone, items_json, environment, provider_transaction_id
                ) VALUES (
                    1, 'cw_legacy_order_reference_12345', 'legacy_request_key_12345',
                    'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                    250000, 'COP', 'aprobada', 'Ana Prueba', 'ana@example.com',
                    '+573001234567',
                    '[{"item_type":"product","item_id":99,"code":"OLD-99","name":"Producto heredado","quantity":1,"unit_price_in_cents":250000}]',
                    'test', 'legacy-transaction-123'
                )
                """
            )

        try:
            ensure_payment_order_schema(legacy_engine)
            ensure_payment_order_schema(legacy_engine)
            Base.metadata.create_all(legacy_engine)
            ensure_ecommerce_schema(legacy_engine)
            ensure_ecommerce_schema(legacy_engine)
            with legacy_engine.connect() as connection:
                order = connection.exec_driver_sql(
                    "SELECT id_usuario, order_status, status FROM payment_orders WHERE id_payment_order = 1"
                ).one()
                foreign_keys = connection.exec_driver_sql(
                    "PRAGMA foreign_key_list (payment_orders)"
                ).all()
                index_names = {
                    index["name"] for index in inspect(legacy_engine).get_indexes("payment_orders")
                }
                detail = connection.exec_driver_sql(
                    """
                    SELECT item_type, item_id_snapshot, id_producto, item_name,
                           quantity, unit_price_in_cents, line_total_in_cents
                    FROM order_details WHERE id_payment_order = 1
                    """
                ).one()
                payment = connection.exec_driver_sql(
                    "SELECT provider, status, amount_in_cents, currency FROM payments"
                ).one()
                transaction = connection.exec_driver_sql(
                    """
                    SELECT provider_transaction_id, status, amount_in_cents, currency
                    FROM payment_transactions
                    """
                ).one()
                payment_order_columns = {
                    column["name"]
                    for column in inspect(legacy_engine).get_columns("payment_orders")
                }
            self.assertEqual(order, (None, "recibido", "aprobada"))
            self.assertTrue(any(foreign_key[2] == "usuarios" for foreign_key in foreign_keys))
            self.assertIn("ix_payment_orders_id_usuario", index_names)
            self.assertEqual(
                detail,
                ("product", 99, None, "Producto heredado", 1, 250000, 250000),
            )
            self.assertEqual(payment, ("payu", "aprobada", 250000, "COP"))
            self.assertIn("id_direccion", payment_order_columns)
            self.assertTrue(any(foreign_key[2] == "direcciones" for foreign_key in foreign_keys))
            self.assertEqual(
                transaction,
                ("legacy-transaction-123", "aprobada", 250000, "COP"),
            )
        finally:
            legacy_engine.dispose()

    def test_client_endpoints_create_update_and_remove_account_and_consent(self):
        self.session.add(Rol(nombre="cliente", estado="activo"))
        self.session.commit()
        client = create_client(
            ClientCreate(
                nombres="Ana",
                apellidos="Prueba",
                tipo_documento="CC",
                numero_documento="12345678",
                direccion="Calle 123",
                telefono="+573001234567",
                email="ana@example.com",
                password="Segura!Clave2026",
                tipo_cliente="empresa",
                razon_social="Ana Prueba SAS",
                acepta_tratamiento_datos=True,
            ),
            self.session,
            None,
        )
        self.assertEqual(client["tipo_cliente"], "empresa")
        self.assertEqual(self.session.query(Usuario).count(), 1)
        self.assertEqual(len(list_clients(self.session, None)), 1)

        client = update_client(
            client["id_cliente"],
            ClientUpdate(estado="inactivo", observaciones="Cuenta pausada"),
            self.session,
            None,
        )
        self.assertEqual(client["estado"], "inactivo")
        result = delete_client(client["id_cliente"], self.session, None)
        self.assertIn("eliminado", result["message"])
        self.assertEqual(self.session.query(Usuario).count(), 0)
    def test_sqlite_migration_preserves_existing_permission_assignments(self):
        legacy_engine = create_engine("sqlite:///:memory:")
        with legacy_engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE roles (id_rol INTEGER PRIMARY KEY, nombre VARCHAR(50))"
            )
            connection.exec_driver_sql(
                "CREATE TABLE permisos (codigo VARCHAR(80) PRIMARY KEY, descripcion VARCHAR(150) NOT NULL)"
            )
            connection.exec_driver_sql(
                """
                CREATE TABLE rol_permisos (
                    id_rol_permiso INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_rol INTEGER NOT NULL,
                    permiso VARCHAR(80) NOT NULL,
                    CONSTRAINT uq_rol_permiso UNIQUE (id_rol, permiso),
                    FOREIGN KEY (id_rol) REFERENCES roles (id_rol)
                )
                """
            )
            connection.exec_driver_sql(
                "INSERT INTO roles (id_rol, nombre) VALUES (1, 'empleado')"
            )
            connection.exec_driver_sql(
                "INSERT INTO permisos (codigo, descripcion) VALUES ('users:read', 'Consultar usuarios')"
            )
            connection.exec_driver_sql(
                "INSERT INTO rol_permisos (id_rol, permiso) VALUES (1, 'users:read')"
            )

        try:
            ensure_role_permission_foreign_key(legacy_engine)
            with legacy_engine.connect() as connection:
                assignment = connection.exec_driver_sql(
                    "SELECT id_rol, permiso FROM rol_permisos"
                ).one()
                foreign_keys = connection.exec_driver_sql(
                    "PRAGMA foreign_key_list (rol_permisos)"
                ).all()
            self.assertEqual(assignment, (1, "users:read"))
            self.assertTrue(
                any(foreign_key[2] == "permisos" for foreign_key in foreign_keys)
            )
        finally:
            legacy_engine.dispose()


if __name__ == "__main__":
    unittest.main()

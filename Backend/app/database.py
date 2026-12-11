import json
import os
from dotenv import load_dotenv
from sqlalchemy import (
    MetaData,
    Table,
    and_,
    create_engine,
    event,
    exists,
    insert,
    inspect,
    or_,
    select,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


DATABASE_URL = normalize_database_url(
    os.getenv("DATABASE_URL") or "sqlite:///./app.db"
)
engine=create_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").strip().casefold() in {"1", "true", "yes"},
)


@event.listens_for(engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    if engine.dialect.name != "sqlite":
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base= declarative_base()


def ensure_role_permission_foreign_key(target_engine=None) -> None:
    target_engine = target_engine or engine
    if "rol_permisos" not in inspect(target_engine).get_table_names():
        return

    constraints = inspect(target_engine).get_foreign_keys("rol_permisos")
    permission_fk_exists = any(
        constraint.get("referred_table") == "permisos"
        and constraint.get("constrained_columns") == ["permiso"]
        and constraint.get("referred_columns") == ["codigo"]
        for constraint in constraints
    )
    if permission_fk_exists:
        return

    if target_engine.dialect.name == "sqlite":
        connection = target_engine.raw_connection()
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=OFF")
            cursor.execute("BEGIN IMMEDIATE")
            cursor.execute("DROP TABLE IF EXISTS rol_permisos_migration")
            cursor.execute(
                """
                CREATE TABLE rol_permisos_migration (
                    id_rol_permiso INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_rol INTEGER NOT NULL,
                    permiso VARCHAR(80) NOT NULL,
                    CONSTRAINT uq_rol_permiso UNIQUE (id_rol, permiso),
                    FOREIGN KEY (id_rol) REFERENCES roles (id_rol) ON DELETE CASCADE,
                    FOREIGN KEY (permiso) REFERENCES permisos (codigo) ON DELETE CASCADE
                )
                """
            )
            cursor.execute(
                """
                INSERT INTO rol_permisos_migration (id_rol_permiso, id_rol, permiso)
                SELECT id_rol_permiso, id_rol, permiso FROM rol_permisos
                """
            )
            cursor.execute("DROP TABLE rol_permisos")
            cursor.execute("ALTER TABLE rol_permisos_migration RENAME TO rol_permisos")
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS ix_rol_permisos_id_rol ON rol_permisos (id_rol)"
            )
            violations = cursor.execute("PRAGMA foreign_key_check (rol_permisos)").fetchall()
            if violations:
                raise RuntimeError("La migración de permisos generó referencias inválidas.")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
            connection.close()
        return

    with target_engine.begin() as connection:
        connection.exec_driver_sql(
            """
            ALTER TABLE rol_permisos
            ADD CONSTRAINT fk_rol_permisos_permiso
            FOREIGN KEY (permiso) REFERENCES permisos (codigo) ON DELETE CASCADE
            """
        )


def ensure_catalog_schema(target_engine=None) -> None:
    target_engine = target_engine or engine
    table_additions = {
        "servicios": {
            "categoria": "VARCHAR(80) NOT NULL DEFAULT 'Servicios digitales'",
            "imagen_url": "VARCHAR(1000)",
            "caracteristicas": "TEXT",
            "condiciones": "TEXT",
        },
        "productos": {
            "categoria": "VARCHAR(80) NOT NULL DEFAULT 'Software'",
            "imagen_url": "VARCHAR(1000)",
            "caracteristicas": "TEXT",
        },
    }
    existing_tables = set(inspect(target_engine).get_table_names())
    if "categorias" in existing_tables:
        table_additions["servicios"]["id_categoria"] = "INTEGER"
        table_additions["productos"]["id_categoria"] = "INTEGER"

    with target_engine.begin() as connection:
        for table, additions in table_additions.items():
            if table not in existing_tables:
                continue
            existing_columns = {
                column["name"] for column in inspect(target_engine).get_columns(table)
            }
            for column, definition in additions.items():
                if column not in existing_columns:
                    if column == "id_categoria" and target_engine.dialect.name == "sqlite":
                        definition = (
                            "INTEGER REFERENCES categorias (id_categoria) ON DELETE SET NULL"
                        )
                    connection.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
                    existing_columns.add(column)

    if "categorias" not in existing_tables:
        return

    for table in ("servicios", "productos"):
        constraints = inspect(target_engine).get_foreign_keys(table)
        category_fk_exists = any(
            constraint.get("referred_table") == "categorias"
            and constraint.get("constrained_columns") == ["id_categoria"]
            and constraint.get("referred_columns") == ["id_categoria"]
            for constraint in constraints
        )
        if target_engine.dialect.name != "sqlite" and not category_fk_exists:
            with target_engine.begin() as connection:
                connection.exec_driver_sql(
                    f"ALTER TABLE {table} ADD CONSTRAINT fk_{table}_categoria "
                    "FOREIGN KEY (id_categoria) REFERENCES categorias (id_categoria) "
                    "ON DELETE SET NULL"
                )

        index_name = f"ix_{table}_id_categoria"
        existing_indexes = {
            index["name"] for index in inspect(target_engine).get_indexes(table)
        }
        if index_name not in existing_indexes:
            with target_engine.begin() as connection:
                connection.exec_driver_sql(
                    f"CREATE INDEX {index_name} ON {table} (id_categoria)"
                )

    category_sources = (
        ("productos", "producto"),
        ("servicios", "servicio"),
    )
    with target_engine.begin() as connection:
        for table, category_type in category_sources:
            if table not in existing_tables:
                continue
            category_names = connection.exec_driver_sql(
                f"SELECT DISTINCT categoria FROM {table} "
                "WHERE categoria IS NOT NULL AND id_categoria IS NULL"
            ).scalars().all()
            for category_name in category_names:
                category_id = connection.execute(
                    text(
                        "SELECT id_categoria FROM categorias "
                        "WHERE tipo = :tipo AND nombre = :nombre"
                    ),
                    {"tipo": category_type, "nombre": category_name},
                ).scalar_one_or_none()
                if category_id is None:
                    connection.execute(
                        text(
                            "INSERT INTO categorias (nombre, tipo, estado) "
                            "VALUES (:nombre, :tipo, 'activo')"
                        ),
                        {"nombre": category_name, "tipo": category_type},
                    )
                    category_id = connection.execute(
                        text(
                            "SELECT id_categoria FROM categorias "
                            "WHERE tipo = :tipo AND nombre = :nombre"
                        ),
                        {"tipo": category_type, "nombre": category_name},
                    ).scalar_one()
                connection.execute(
                    text(
                        f"UPDATE {table} SET id_categoria = :category_id "
                        "WHERE categoria = :category_name AND id_categoria IS NULL"
                    ),
                    {"category_id": category_id, "category_name": category_name},
                )


def ensure_payment_order_schema(target_engine=None) -> None:
    target_engine = target_engine or engine
    if "payment_orders" not in inspect(target_engine).get_table_names():
        return

    existing_columns = {
        column["name"] for column in inspect(target_engine).get_columns("payment_orders")
    }
    with target_engine.begin() as connection:
        if "order_status" not in existing_columns:
            connection.exec_driver_sql(
                "ALTER TABLE payment_orders ADD COLUMN order_status "
                "VARCHAR(20) NOT NULL DEFAULT 'recibido'"
            )
        if "id_usuario" not in existing_columns:
            if target_engine.dialect.name != "sqlite":
                connection.exec_driver_sql(
                    "ALTER TABLE payment_orders ADD COLUMN id_usuario INTEGER NULL"
                )
            else:
                connection.exec_driver_sql(
                    "ALTER TABLE payment_orders ADD COLUMN id_usuario INTEGER "
                    "REFERENCES usuarios (id_usuario) ON DELETE SET NULL"
                )

    if target_engine.dialect.name == "mysql":
        constraints = inspect(target_engine).get_foreign_keys("payment_orders")
        user_fk_exists = any(
            constraint.get("referred_table") == "usuarios"
            and constraint.get("constrained_columns") == ["id_usuario"]
            and constraint.get("referred_columns") == ["id_usuario"]
            for constraint in constraints
        )
        if not user_fk_exists:
            with target_engine.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE payment_orders "
                    "ADD CONSTRAINT fk_payment_orders_usuario "
                    "FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario) "
                    "ON DELETE SET NULL"
                )

    existing_indexes = {
        index["name"] for index in inspect(target_engine).get_indexes("payment_orders")
    }
    if "ix_payment_orders_id_usuario" not in existing_indexes:
        with target_engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE INDEX ix_payment_orders_id_usuario "
                "ON payment_orders (id_usuario)"
            )


def ensure_ecommerce_schema(target_engine=None) -> None:
    target_engine = target_engine or engine
    table_names = set(inspect(target_engine).get_table_names())
    if "payment_orders" not in table_names or "direcciones" not in table_names:
        return

    order_columns = {
        column["name"] for column in inspect(target_engine).get_columns("payment_orders")
    }
    if "provider_transaction_id" not in order_columns:
        with target_engine.begin() as connection:
            connection.exec_driver_sql(
                "ALTER TABLE payment_orders ADD COLUMN provider_transaction_id VARCHAR(100)"
            )
            if "wompi_transaction_id" in order_columns:
                connection.exec_driver_sql(
                    "UPDATE payment_orders SET provider_transaction_id = wompi_transaction_id "
                    "WHERE provider_transaction_id IS NULL"
                )
    additions = {
        "direccion_entrega": "VARCHAR(200)",
        "ciudad_entrega": "VARCHAR(80)",
        "departamento_entrega": "VARCHAR(80)",
    }
    if "id_direccion" not in order_columns:
        if target_engine.dialect.name == "sqlite":
            additions["id_direccion"] = (
                "INTEGER REFERENCES direcciones (id_direccion) ON DELETE SET NULL"
            )
        else:
            additions["id_direccion"] = "INTEGER"

    with target_engine.begin() as connection:
        for column, definition in additions.items():
            if column not in order_columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE payment_orders ADD COLUMN {column} {definition}"
                )

    if target_engine.dialect.name == "mysql":
        foreign_keys = inspect(target_engine).get_foreign_keys("payment_orders")
        address_fk_exists = any(
            constraint.get("referred_table") == "direcciones"
            and constraint.get("constrained_columns") == ["id_direccion"]
            and constraint.get("referred_columns") == ["id_direccion"]
            for constraint in foreign_keys
        )
        if not address_fk_exists:
            with target_engine.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE payment_orders "
                    "ADD CONSTRAINT fk_payment_orders_direccion "
                    "FOREIGN KEY (id_direccion) REFERENCES direcciones (id_direccion) "
                    "ON DELETE SET NULL"
                )

    order_indexes = {
        index["name"] for index in inspect(target_engine).get_indexes("payment_orders")
    }
    if "ix_payment_orders_id_direccion" not in order_indexes:
        with target_engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE INDEX ix_payment_orders_id_direccion "
                "ON payment_orders (id_direccion)"
            )

    required_tables = {
        "payment_orders",
        "order_details",
        "payments",
        "payment_transactions",
        "productos",
        "servicios",
    }
    if not required_tables.issubset(table_names):
        return

    metadata = MetaData()
    orders = Table("payment_orders", metadata, autoload_with=target_engine)
    details = Table("order_details", metadata, autoload_with=target_engine)
    payments = Table("payments", metadata, autoload_with=target_engine)
    transactions = Table("payment_transactions", metadata, autoload_with=target_engine)
    products = Table("productos", metadata, autoload_with=target_engine)
    services = Table("servicios", metadata, autoload_with=target_engine)

    with target_engine.begin() as connection:
        missing_payment = ~exists(
            select(payments.c.id_payment).where(
                payments.c.id_payment_order == orders.c.id_payment_order
            )
        )
        missing_details = and_(
            orders.c.items_json != "[]",
            ~exists(
                select(details.c.id_order_detail).where(
                    details.c.id_payment_order == orders.c.id_payment_order
                )
            ),
        )
        missing_transaction = and_(
            orders.c.provider_transaction_id.is_not(None),
            ~exists(
                select(transactions.c.id_payment_transaction).where(
                    transactions.c.provider_transaction_id
                    == orders.c.provider_transaction_id
                )
            ),
        )
        order_rows = connection.execute(
            select(
                orders.c.id_payment_order,
                orders.c.reference,
                orders.c.idempotency_key,
                orders.c.amount_in_cents,
                orders.c.currency,
                orders.c.status,
                orders.c.provider_transaction_id,
                orders.c.items_json,
            ).where(or_(missing_payment, missing_details, missing_transaction))
        ).mappings()
        for order in order_rows:
            existing_details = {
                (row["item_type"], row["item_id_snapshot"])
                for row in connection.execute(
                    select(details.c.item_type, details.c.item_id_snapshot).where(
                        details.c.id_payment_order == order["id_payment_order"]
                    )
                ).mappings()
            }
            try:
                items = json.loads(order["items_json"])
            except (TypeError, json.JSONDecodeError) as error:
                raise RuntimeError(
                    f"El pedido {order['reference']} tiene un detalle JSON inválido."
                ) from error
            if not isinstance(items, list):
                raise RuntimeError(
                    f"El pedido {order['reference']} no contiene una lista de artículos válida."
                )

            for item in items:
                if not isinstance(item, dict):
                    raise RuntimeError(
                        f"El pedido {order['reference']} contiene un artículo inválido."
                    )
                try:
                    item_type = item["item_type"]
                    item_id = int(item["item_id"])
                    quantity = int(item["quantity"])
                    unit_price = int(item["unit_price_in_cents"])
                    item_code = str(item["code"])
                    item_name = str(item["name"])
                except (KeyError, TypeError, ValueError) as error:
                    raise RuntimeError(
                        f"El pedido {order['reference']} contiene un artículo incompleto."
                    ) from error
                if (
                    item_type not in {"product", "service"}
                    or item_id < 1
                    or quantity < 1
                    or unit_price < 0
                    or not item_code.strip()
                    or not item_name.strip()
                ):
                    raise RuntimeError(
                        f"El pedido {order['reference']} contiene valores de artículo inválidos."
                    )
                if (item_type, item_id) in existing_details:
                    continue

                catalog = products if item_type == "product" else services
                catalog_id = (
                    "id_producto" if item_type == "product" else "id_servicio"
                )
                linked_catalog_id = connection.execute(
                    select(catalog.c[catalog_id]).where(catalog.c[catalog_id] == item_id)
                ).scalar_one_or_none()
                connection.execute(
                    insert(details).values(
                        id_payment_order=order["id_payment_order"],
                        item_type=item_type,
                        item_id_snapshot=item_id,
                        id_producto=linked_catalog_id if item_type == "product" else None,
                        id_servicio=linked_catalog_id if item_type == "service" else None,
                        item_code=item_code,
                        item_name=item_name,
                        quantity=quantity,
                        unit_price_in_cents=unit_price,
                        line_total_in_cents=unit_price * quantity,
                    )
                )

            payment_id = connection.execute(
                select(payments.c.id_payment)
                .where(payments.c.id_payment_order == order["id_payment_order"])
                .order_by(payments.c.id_payment)
                .limit(1)
            ).scalar_one_or_none()
            if payment_id is None:
                connection.execute(
                    insert(payments).values(
                        id_payment_order=order["id_payment_order"],
                        provider="payu",
                        idempotency_key=order["idempotency_key"],
                        amount_in_cents=order["amount_in_cents"],
                        currency=order["currency"],
                        status=order["status"],
                    )
                )
                payment_id = connection.execute(
                    select(payments.c.id_payment).where(
                        payments.c.id_payment_order == order["id_payment_order"],
                        payments.c.provider == "payu",
                    )
                ).scalar_one()

            provider_transaction_id = order["provider_transaction_id"]
            if provider_transaction_id:
                existing_transaction = connection.execute(
                    select(
                        transactions.c.id_payment_transaction,
                        transactions.c.id_payment,
                    ).where(
                        transactions.c.provider_transaction_id == provider_transaction_id
                    )
                ).first()
                if existing_transaction is None:
                    connection.execute(
                        insert(transactions).values(
                            id_payment=payment_id,
                            provider_transaction_id=provider_transaction_id,
                            status=order["status"],
                            amount_in_cents=order["amount_in_cents"],
                            currency=order["currency"],
                        )
                    )
                elif existing_transaction.id_payment != payment_id:
                    raise RuntimeError(
                        "Una transacción PayU aparece asociada a más de un pedido."
                    )


def get_db():
    db= SessionLocal()
    try:
        yield db
    finally:
        db.close
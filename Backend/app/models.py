from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    DateTime,
    TIMESTAMP,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship

from .database import Base


class Rol (Base):
    __tablename__ = "roles"
    id_rol = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre= Column(String(50), unique=True, nullable=False)
    descripcion = Column(String(255), nullable=True)
    estado = Column(String(20), default="activo")
    fecha_creacion = Column(TIMESTAMP, nullable=True)


class Permiso(Base):
    __tablename__ = "permisos"

    codigo = Column(String(80), primary_key=True)
    descripcion = Column(String(150), nullable=False)


class RolPermiso(Base):
    __tablename__ = "rol_permisos"
    __table_args__ = (UniqueConstraint("id_rol", "permiso", name="uq_rol_permiso"),)

    id_rol_permiso = Column(Integer, primary_key=True, autoincrement=True)
    id_rol = Column(Integer, ForeignKey("roles.id_rol", ondelete="CASCADE"), nullable=False, index=True)
    permiso = Column(
        String(80),
        ForeignKey("permisos.codigo", ondelete="CASCADE"),
        nullable=False,
    )


class Usuario(Base):
    __tablename__ = "usuarios"
    id_usuario = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_rol = Column(Integer, ForeignKey("roles.id_rol"), nullable=False)
    nombres = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False)
    tipo_documento = Column(String(20), nullable=False)
    numero_documento = Column(String(30),unique=True, nullable=False)
    direccion = Column(String(200), nullable=True)
    telefono = Column(String(30), nullable=True)
    email = Column(String(150), unique=True, nullable=False)
    password = Column(String(255), nullable=False)
    foto = Column(String(255), nullable=True)
    estado = Column(String(20), default="activo", nullable=False)
    ultimo_acceso = Column(DateTime, nullable=True)
    fecha_registro = Column (TIMESTAMP, nullable=True)
    fecha_actualizacion = Column (TIMESTAMP, nullable=True)
    cliente = relationship(
        "Cliente",
        back_populates="usuario",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )
    payment_orders = relationship(
        "PaymentOrder",
        back_populates="customer",
        passive_deletes=True,
    )
    direcciones = relationship(
        "Direccion",
        back_populates="usuario",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(64), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())


class Cliente(Base):
    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint(
            "tipo_cliente IN ('persona', 'empresa')",
            name="ck_clientes_tipo",
        ),
        CheckConstraint(
            "estado IN ('activo', 'inactivo')",
            name="ck_clientes_estado",
        ),
    )

    id_cliente = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    tipo_cliente = Column(String(10), nullable=False, default="persona", server_default="persona")
    razon_social = Column(String(150), nullable=True)
    observaciones = Column(String(500), nullable=True)
    estado = Column(String(10), nullable=False, default="activo", server_default="activo")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    usuario = relationship("Usuario", back_populates="cliente")


class Categoria(Base):
    __tablename__ = "categorias"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('producto', 'servicio')",
            name="ck_categorias_tipo",
        ),
        CheckConstraint(
            "estado IN ('activo', 'inactivo')",
            name="ck_categorias_estado",
        ),
        UniqueConstraint("tipo", "nombre", name="uq_categorias_tipo_nombre"),
    )

    id_categoria = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(80), nullable=False)
    tipo = Column(String(20), nullable=False)
    descripcion = Column(String(255), nullable=True)
    estado = Column(String(10), nullable=False, default="activo", server_default="activo")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    productos = relationship("Producto", back_populates="categoria_relacion")
    servicios = relationship("Servicio", back_populates="categoria_relacion")


class Direccion(Base):
    __tablename__ = "direcciones"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('activa', 'inactiva')",
            name="ck_direcciones_estado",
        ),
    )

    id_direccion = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    alias = Column(String(60), nullable=True)
    direccion = Column(String(200), nullable=False)
    ciudad = Column(String(80), nullable=False)
    departamento = Column(String(80), nullable=False)
    codigo_postal = Column(String(20), nullable=True)
    pais = Column(String(80), nullable=False, default="Colombia", server_default="Colombia")
    es_predeterminada = Column(Boolean, nullable=False, default=False, server_default="0")
    estado = Column(String(10), nullable=False, default="activa", server_default="activa")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    usuario = relationship("Usuario", back_populates="direcciones")
    pedidos = relationship("PaymentOrder", back_populates="direccion")


class Servicio(Base):
    __tablename__ = "servicios"
    __table_args__ = (
        CheckConstraint(
            "precio_base IS NULL OR precio_base >= 0",
            name="ck_servicios_precio_no_negativo",
        ),
        CheckConstraint(
            "estado IN ('activo', 'inactivo')",
            name="ck_servicios_estado",
        ),
    )

    id_servicio = Column(Integer, primary_key=True, autoincrement=True)
    codigo = Column(String(40), nullable=False, unique=True)
    nombre = Column(String(120), nullable=False, unique=True)
    descripcion = Column(Text, nullable=True)
    categoria = Column(
        String(80),
        nullable=False,
        default="Servicios digitales",
        server_default="Servicios digitales",
    )
    id_categoria = Column(
        Integer,
        ForeignKey("categorias.id_categoria", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    imagen_url = Column(String(1000), nullable=True)
    caracteristicas = Column(Text, nullable=True)
    condiciones = Column(Text, nullable=True)
    precio_base = Column(Numeric(12, 2), nullable=True)
    moneda = Column(String(3), nullable=False, default="COP", server_default="COP")
    estado = Column(String(10), nullable=False, default="activo", server_default="activo")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    categoria_relacion = relationship("Categoria", back_populates="servicios")


class Producto(Base):
    __tablename__ = "productos"
    __table_args__ = (
        CheckConstraint("precio >= 0", name="ck_productos_precio_no_negativo"),
        CheckConstraint("existencias >= 0", name="ck_productos_existencias_no_negativas"),
        CheckConstraint(
            "estado IN ('activo', 'inactivo')",
            name="ck_productos_estado",
        ),
    )

    id_producto = Column(Integer, primary_key=True, autoincrement=True)
    codigo = Column(String(40), nullable=False, unique=True)
    nombre = Column(String(120), nullable=False)
    descripcion = Column(Text, nullable=True)
    categoria = Column(String(80), nullable=False, default="Software", server_default="Software")
    id_categoria = Column(
        Integer,
        ForeignKey("categorias.id_categoria", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    imagen_url = Column(String(1000), nullable=True)
    caracteristicas = Column(Text, nullable=True)
    precio = Column(Numeric(12, 2), nullable=False)
    moneda = Column(String(3), nullable=False, default="COP", server_default="COP")
    existencias = Column(Integer, nullable=False, default=0, server_default="0")
    estado = Column(String(10), nullable=False, default="activo", server_default="activo")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    categoria_relacion = relationship("Categoria", back_populates="productos")


class AceptacionTratamientoDatos(Base):
    __tablename__ = "aceptaciones_tratamiento_datos"

    id_aceptacion = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    aceptada = Column(Boolean, nullable=False, default=True)
    fecha_aceptacion = Column(TIMESTAMP, nullable=False)


class PaymentOrder(Base):
    __tablename__ = "payment_orders"
    __table_args__ = (
        CheckConstraint("amount_in_cents > 0", name="ck_payment_orders_amount_positive"),
        CheckConstraint(
            "status IN ('pendiente', 'aprobada', 'rechazada', 'cancelada')",
            name="ck_payment_orders_status",
        ),
        CheckConstraint(
            "order_status IN ('recibido', 'en_proceso', 'completado', 'cancelado')",
            name="ck_payment_orders_order_status",
        ),
    )

    id_payment_order = Column(Integer, primary_key=True, autoincrement=True)
    reference = Column(String(80), nullable=False, unique=True, index=True)
    id_usuario = Column(
        Integer,
        ForeignKey("usuarios.id_usuario", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    id_direccion = Column(
        Integer,
        ForeignKey("direcciones.id_direccion", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    idempotency_key = Column(String(64), nullable=False, unique=True)
    request_fingerprint = Column(String(64), nullable=False)
    amount_in_cents = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False, default="COP", server_default="COP")
    status = Column(String(12), nullable=False, default="pendiente", server_default="pendiente")
    order_status = Column(
        String(20),
        nullable=False,
        default="recibido",
        server_default="recibido",
    )
    customer_name = Column(String(100), nullable=False)
    customer_email = Column(String(150), nullable=False)
    customer_phone = Column(String(30), nullable=False)
    direccion_entrega = Column(String(200), nullable=True)
    ciudad_entrega = Column(String(80), nullable=True)
    departamento_entrega = Column(String(80), nullable=True)
    items_json = Column(Text, nullable=False)
    environment = Column(String(8), nullable=False)
    provider_transaction_id = Column(String(100), nullable=True, unique=True)
    inventory_applied = Column(Boolean, nullable=False, default=False, server_default="0")
    inventory_issue = Column(Boolean, nullable=False, default=False, server_default="0")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )
    customer = relationship("Usuario", back_populates="payment_orders")
    direccion = relationship("Direccion", back_populates="pedidos")
    detalles = relationship(
        "OrderDetail",
        back_populates="pedido",
        cascade="all, delete-orphan",
        order_by="OrderDetail.id_order_detail",
        passive_deletes=True,
    )
    pagos = relationship(
        "Payment",
        back_populates="pedido",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class OrderDetail(Base):
    __tablename__ = "order_details"
    __table_args__ = (
        CheckConstraint(
            "item_type IN ('product', 'service')",
            name="ck_order_details_item_type",
        ),
        CheckConstraint("quantity > 0", name="ck_order_details_quantity_positive"),
        CheckConstraint(
            "item_id_snapshot > 0",
            name="ck_order_details_item_id_positive",
        ),
        CheckConstraint(
            "unit_price_in_cents >= 0 AND line_total_in_cents >= 0",
            name="ck_order_details_amounts_non_negative",
        ),
        CheckConstraint(
            "line_total_in_cents = unit_price_in_cents * quantity",
            name="ck_order_details_line_total",
        ),
        CheckConstraint(
            "(item_type = 'product' AND id_servicio IS NULL) OR "
            "(item_type = 'service' AND id_producto IS NULL)",
            name="ck_order_details_catalog_reference",
        ),
        UniqueConstraint(
            "id_payment_order",
            "item_type",
            "item_id_snapshot",
            name="uq_order_details_item",
        ),
    )

    id_order_detail = Column(Integer, primary_key=True, autoincrement=True)
    id_payment_order = Column(
        Integer,
        ForeignKey("payment_orders.id_payment_order", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_type = Column(String(10), nullable=False)
    item_id_snapshot = Column(Integer, nullable=False)
    id_producto = Column(
        Integer,
        ForeignKey("productos.id_producto", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    id_servicio = Column(
        Integer,
        ForeignKey("servicios.id_servicio", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    item_code = Column(String(40), nullable=False)
    item_name = Column(String(120), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price_in_cents = Column(Integer, nullable=False)
    line_total_in_cents = Column(Integer, nullable=False)
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())

    pedido = relationship("PaymentOrder", back_populates="detalles")
    producto = relationship("Producto")
    servicio = relationship("Servicio")


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount_in_cents > 0", name="ck_payments_amount_positive"),
        CheckConstraint(
            "status IN ('pendiente', 'aprobada', 'rechazada', 'cancelada')",
            name="ck_payments_status",
        ),
        UniqueConstraint(
            "provider",
            "idempotency_key",
            name="uq_payments_provider_idempotency",
        ),
    )

    id_payment = Column(Integer, primary_key=True, autoincrement=True)
    id_payment_order = Column(
        Integer,
        ForeignKey("payment_orders.id_payment_order", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider = Column(String(30), nullable=False)
    idempotency_key = Column(String(64), nullable=False)
    amount_in_cents = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False)
    status = Column(String(12), nullable=False, default="pendiente", server_default="pendiente")
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    pedido = relationship("PaymentOrder", back_populates="pagos")
    transacciones = relationship(
        "PaymentTransaction",
        back_populates="pago",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"
    __table_args__ = (
        CheckConstraint("amount_in_cents > 0", name="ck_payment_transactions_amount_positive"),
        CheckConstraint(
            "status IN ('pendiente', 'aprobada', 'rechazada', 'cancelada')",
            name="ck_payment_transactions_status",
        ),
    )

    id_payment_transaction = Column(Integer, primary_key=True, autoincrement=True)
    id_payment = Column(
        Integer,
        ForeignKey("payments.id_payment", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider_transaction_id = Column(String(100), nullable=False, unique=True)
    status = Column(String(12), nullable=False)
    amount_in_cents = Column(Integer, nullable=False)
    currency = Column(String(3), nullable=False)
    fecha_creacion = Column(TIMESTAMP, nullable=False, server_default=func.current_timestamp())
    fecha_actualizacion = Column(
        TIMESTAMP,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    pago = relationship("Payment", back_populates="transacciones")
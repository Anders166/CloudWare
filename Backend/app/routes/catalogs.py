import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from ..auth import hash_password
from ..database import get_db
from ..dependencies import require_permission
from ..models import (
    AceptacionTratamientoDatos,
    Categoria,
    Cliente,
    Producto,
    Rol,
    Servicio,
    Usuario,
)
from ..validation import (
    validate_address,
    validate_document_number,
    validate_email,
    validate_name,
    validate_password,
    validate_phone,
)


router = APIRouter(prefix="/admin", tags=["gestión de catálogos"])
CODE_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._-]{0,39}$")
NAME_PATTERN = re.compile(r"^[\w][\w .,'’&()/+-]{0,119}$", re.UNICODE)
PERSONAL_PASSWORD_OMIT = {"de", "la", "las", "los", "del"}


def normalize_code(value: str) -> str:
    normalized = value.strip().upper()
    if not CODE_PATTERN.fullmatch(normalized):
        raise ValueError("Usa letras, números, puntos, guiones o guiones bajos en el código.")
    return normalized


def normalize_name(value: str) -> str:
    normalized = value.strip()
    if not NAME_PATTERN.fullmatch(normalized):
        raise ValueError("El nombre contiene caracteres no permitidos.")
    return normalized


def normalize_description(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    if len(normalized) > 5000:
        raise ValueError("La descripción no puede superar 5000 caracteres.")
    return normalized or None


def normalize_catalog_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    if len(normalized) > 5000:
        raise ValueError("El texto no puede superar 5000 caracteres.")
    return normalized or None


def normalize_image_url(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    if normalized and not re.fullmatch(r"https://[^\s]+", normalized, re.IGNORECASE):
        raise ValueError("La imagen debe usar una URL HTTPS válida.")
    return normalized or None


def normalize_currency(value: str) -> str:
    normalized = value.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", normalized):
        raise ValueError("La moneda debe usar un código de tres letras, como COP.")
    return normalized


def validate_personal_password(password: str, nombres: str, apellidos: str) -> None:
    terms = re.findall(r"[^\W_]+", f"{nombres} {apellidos}", re.UNICODE)
    if any(
        term.casefold() in password.casefold()
        for term in terms
        if len(term) >= 2 and term.casefold() not in PERSONAL_PASSWORD_OMIT
    ):
        raise ValueError("La contraseña no puede incluir el nombre ni el apellido.")


class ServiceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(min_length=1, max_length=40)
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=5000)
    categoria: str = Field(default="Servicios digitales", min_length=2, max_length=80)
    imagen_url: str | None = Field(default=None, max_length=1000)
    caracteristicas: str | None = Field(default=None, max_length=5000)
    condiciones: str | None = Field(default=None, max_length=5000)
    precio_base: Decimal | None = Field(default=None, ge=0)
    moneda: str = Field(default="COP", min_length=3, max_length=3)
    estado: Literal["activo", "inactivo"] = "activo"

    @field_validator("codigo")
    @classmethod
    def validate_code(cls, value: str) -> str:
        return normalize_code(value)

    @field_validator("nombre")
    @classmethod
    def validate_service_name(cls, value: str) -> str:
        return normalize_name(value)

    @field_validator("descripcion")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return normalize_description(value)

    @field_validator("categoria")
    @classmethod
    def validate_category(cls, value: str) -> str:
        return normalize_name(value)

    @field_validator("imagen_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return normalize_image_url(value)

    @field_validator("caracteristicas", "condiciones")
    @classmethod
    def validate_catalog_text(cls, value: str | None) -> str | None:
        return normalize_catalog_text(value)

    @field_validator("moneda")
    @classmethod
    def validate_currency_code(cls, value: str) -> str:
        return normalize_currency(value)


class ServiceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str | None = Field(default=None, min_length=1, max_length=40)
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=5000)
    categoria: str | None = Field(default=None, min_length=2, max_length=80)
    imagen_url: str | None = Field(default=None, max_length=1000)
    caracteristicas: str | None = Field(default=None, max_length=5000)
    condiciones: str | None = Field(default=None, max_length=5000)
    precio_base: Decimal | None = Field(default=None, ge=0)
    moneda: str | None = Field(default=None, min_length=3, max_length=3)
    estado: Literal["activo", "inactivo"] | None = None

    @field_validator("codigo")
    @classmethod
    def validate_code(cls, value: str | None) -> str | None:
        return normalize_code(value) if value is not None else None

    @field_validator("nombre")
    @classmethod
    def validate_service_name(cls, value: str | None) -> str | None:
        return normalize_name(value) if value is not None else None

    @field_validator("descripcion")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return normalize_description(value)

    @field_validator("categoria")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        return normalize_name(value) if value is not None else None

    @field_validator("imagen_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return normalize_image_url(value)

    @field_validator("caracteristicas", "condiciones")
    @classmethod
    def validate_catalog_text(cls, value: str | None) -> str | None:
        return normalize_catalog_text(value)

    @field_validator("moneda")
    @classmethod
    def validate_currency_code(cls, value: str | None) -> str | None:
        return normalize_currency(value) if value is not None else None


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(min_length=1, max_length=40)
    nombre: str = Field(min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=5000)
    categoria: str = Field(default="Software", min_length=2, max_length=80)
    imagen_url: str | None = Field(default=None, max_length=1000)
    caracteristicas: str | None = Field(default=None, max_length=5000)
    precio: Decimal = Field(ge=0)
    moneda: str = Field(default="COP", min_length=3, max_length=3)
    existencias: int = Field(default=0, ge=0)
    estado: Literal["activo", "inactivo"] = "activo"

    @field_validator("codigo")
    @classmethod
    def validate_code(cls, value: str) -> str:
        return normalize_code(value)

    @field_validator("nombre")
    @classmethod
    def validate_product_name(cls, value: str) -> str:
        return normalize_name(value)

    @field_validator("descripcion")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return normalize_description(value)

    @field_validator("categoria")
    @classmethod
    def validate_category(cls, value: str) -> str:
        return normalize_name(value)

    @field_validator("imagen_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return normalize_image_url(value)

    @field_validator("caracteristicas")
    @classmethod
    def validate_features(cls, value: str | None) -> str | None:
        return normalize_catalog_text(value)

    @field_validator("moneda")
    @classmethod
    def validate_currency_code(cls, value: str) -> str:
        return normalize_currency(value)


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str | None = Field(default=None, min_length=1, max_length=40)
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    descripcion: str | None = Field(default=None, max_length=5000)
    categoria: str | None = Field(default=None, min_length=2, max_length=80)
    imagen_url: str | None = Field(default=None, max_length=1000)
    caracteristicas: str | None = Field(default=None, max_length=5000)
    precio: Decimal | None = Field(default=None, ge=0)
    moneda: str | None = Field(default=None, min_length=3, max_length=3)
    existencias: int | None = Field(default=None, ge=0)
    estado: Literal["activo", "inactivo"] | None = None

    @field_validator("codigo")
    @classmethod
    def validate_code(cls, value: str | None) -> str | None:
        return normalize_code(value) if value is not None else None

    @field_validator("nombre")
    @classmethod
    def validate_product_name(cls, value: str | None) -> str | None:
        return normalize_name(value) if value is not None else None

    @field_validator("descripcion")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return normalize_description(value)

    @field_validator("categoria")
    @classmethod
    def validate_category(cls, value: str | None) -> str | None:
        return normalize_name(value) if value is not None else None

    @field_validator("imagen_url")
    @classmethod
    def validate_image_url(cls, value: str | None) -> str | None:
        return normalize_image_url(value)

    @field_validator("caracteristicas")
    @classmethod
    def validate_features(cls, value: str | None) -> str | None:
        return normalize_catalog_text(value)

    @field_validator("moneda")
    @classmethod
    def validate_currency_code(cls, value: str | None) -> str | None:
        return normalize_currency(value) if value is not None else None


class ClientCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombres: str = Field(min_length=2, max_length=100)
    apellidos: str = Field(min_length=2, max_length=100)
    tipo_documento: Literal["CC", "CE", "TI", "PASAPORTE", "NIT"]
    numero_documento: str = Field(min_length=5, max_length=30)
    direccion: str = Field(min_length=1, max_length=200)
    telefono: str = Field(min_length=1, max_length=30)
    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=10, max_length=72)
    tipo_cliente: Literal["persona", "empresa"] = "persona"
    razon_social: str | None = Field(default=None, max_length=150)
    observaciones: str | None = Field(default=None, max_length=500)
    acepta_tratamiento_datos: Literal[True]

    @field_validator("nombres", "apellidos")
    @classmethod
    def validate_names(cls, value: str) -> str:
        return validate_name(value)

    @field_validator("numero_documento")
    @classmethod
    def validate_document(cls, value: str) -> str:
        return validate_document_number(value)

    @field_validator("direccion")
    @classmethod
    def validate_client_address(cls, value: str) -> str:
        return validate_address(value)

    @field_validator("telefono")
    @classmethod
    def validate_client_phone(cls, value: str) -> str:
        return validate_phone(value)

    @field_validator("email")
    @classmethod
    def validate_client_email(cls, value: str) -> str:
        return validate_email(value)

    @field_validator("password")
    @classmethod
    def validate_client_password(cls, value: str) -> str:
        return validate_password(value)

    @field_validator("razon_social", "observaciones")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_client_details(self):
        validate_personal_password(self.password, self.nombres, self.apellidos)
        if self.tipo_cliente == "empresa" and not self.razon_social:
            raise ValueError("La razón social es obligatoria para clientes empresa.")
        return self


class ClientUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo_cliente: Literal["persona", "empresa"] | None = None
    razon_social: str | None = Field(default=None, max_length=150)
    observaciones: str | None = Field(default=None, max_length=500)
    estado: Literal["activo", "inactivo"] | None = None

    @field_validator("razon_social", "observaciones")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


def ensure_non_nullable_changes(changes: dict, nullable_fields: set[str]) -> None:
    if not changes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se recibieron cambios.")
    if any(value is None and key not in nullable_fields for key, value in changes.items()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Los campos obligatorios no pueden ser nulos.",
        )


def ensure_unique_catalog_values(
    db: Session,
    model,
    values: dict[str, object],
    current_id: int | None = None,
) -> None:
    filters = []
    for field in ("codigo", "nombre"):
        value = values.get(field)
        if value:
            column = getattr(model, field)
            comparison = func.lower(column) == str(value).casefold() if field == "nombre" else column == value
            filters.append(comparison)
    if not filters:
        return

    query = db.query(model)
    if current_id is not None:
        id_field = model.id_servicio if model is Servicio else model.id_producto
        query = query.filter(id_field != current_id)
    if query.filter(or_(*filters)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El código o nombre ya está registrado.")


def assign_catalog_category(
    db: Session,
    item: Producto | Servicio,
    category_name: str,
    category_type: Literal["producto", "servicio"],
) -> None:
    category = (
        db.query(Categoria)
        .filter(
            Categoria.tipo == category_type,
            Categoria.nombre == category_name,
        )
        .first()
    )
    if category is None:
        category = Categoria(nombre=category_name, tipo=category_type)
        db.add(category)
        db.flush()
    item.id_categoria = category.id_categoria


def get_service(db: Session, service_id: int) -> Servicio:
    service = db.query(Servicio).filter(Servicio.id_servicio == service_id).first()
    if service is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el servicio.")
    return service


def get_product(db: Session, product_id: int) -> Producto:
    product = db.query(Producto).filter(Producto.id_producto == product_id).first()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el producto.")
    return product


def get_client(db: Session, client_id: int) -> Cliente:
    client = (
        db.query(Cliente)
        .options(joinedload(Cliente.usuario))
        .filter(Cliente.id_cliente == client_id)
        .first()
    )
    if client is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el cliente.")
    return client


def serialize_service(service: Servicio) -> dict[str, object]:
    return {
        "id_servicio": service.id_servicio,
        "codigo": service.codigo,
        "nombre": service.nombre,
        "descripcion": service.descripcion,
        "categoria": service.categoria,
        "id_categoria": service.id_categoria,
        "imagen_url": service.imagen_url,
        "caracteristicas": service.caracteristicas,
        "condiciones": service.condiciones,
        "precio_base": service.precio_base,
        "moneda": service.moneda,
        "estado": service.estado,
        "fecha_creacion": service.fecha_creacion.isoformat() if service.fecha_creacion else None,
    }


def serialize_product(product: Producto) -> dict[str, object]:
    return {
        "id_producto": product.id_producto,
        "codigo": product.codigo,
        "nombre": product.nombre,
        "descripcion": product.descripcion,
        "categoria": product.categoria,
        "id_categoria": product.id_categoria,
        "imagen_url": product.imagen_url,
        "caracteristicas": product.caracteristicas,
        "precio": product.precio,
        "moneda": product.moneda,
        "existencias": product.existencias,
        "estado": product.estado,
        "fecha_creacion": product.fecha_creacion.isoformat() if product.fecha_creacion else None,
    }


def serialize_client(client: Cliente) -> dict[str, object]:
    user = client.usuario
    return {
        "id_cliente": client.id_cliente,
        "id_usuario": client.id_usuario,
        "nombres": user.nombres,
        "apellidos": user.apellidos,
        "tipo_documento": user.tipo_documento,
        "numero_documento": user.numero_documento,
        "direccion": user.direccion,
        "telefono": user.telefono,
        "email": user.email,
        "tipo_cliente": client.tipo_cliente,
        "razon_social": client.razon_social,
        "observaciones": client.observaciones,
        "estado": client.estado,
        "fecha_creacion": client.fecha_creacion.isoformat() if client.fecha_creacion else None,
    }


@router.get("/services")
def list_services(
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("services:read")),
):
    services = db.query(Servicio).order_by(Servicio.nombre).all()
    return [serialize_service(service) for service in services]


@router.get("/services/{service_id}")
def get_service_detail(
    service_id: int,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("services:read")),
):
    return serialize_service(get_service(db, service_id))


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_service(
    payload: ServiceCreate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("services:create")),
):
    values = payload.model_dump()
    ensure_unique_catalog_values(db, Servicio, values)
    service = Servicio(**values)
    assign_catalog_category(db, service, service.categoria, "servicio")
    db.add(service)
    try:
        db.commit()
        db.refresh(service)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El código o nombre ya está registrado.") from error
    return serialize_service(service)


@router.patch("/services/{service_id}")
def update_service(
    service_id: int,
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("services:update")),
):
    service = get_service(db, service_id)
    changes = payload.model_dump(exclude_unset=True)
    ensure_non_nullable_changes(
        changes,
        {"descripcion", "imagen_url", "caracteristicas", "condiciones", "precio_base"},
    )
    ensure_unique_catalog_values(db, Servicio, changes, current_id=service_id)
    for field, value in changes.items():
        setattr(service, field, value)
    if "categoria" in changes:
        assign_catalog_category(db, service, service.categoria, "servicio")
    try:
        db.commit()
        db.refresh(service)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No se pudo actualizar el servicio.") from error
    return serialize_service(service)


@router.delete("/services/{service_id}")
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("services:delete")),
):
    service = get_service(db, service_id)
    db.delete(service)
    db.commit()
    return {"message": "El servicio fue eliminado correctamente."}


@router.get("/products")
def list_products(
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("products:read")),
):
    products = db.query(Producto).order_by(Producto.nombre).all()
    return [serialize_product(product) for product in products]


@router.get("/products/{product_id}")
def get_product_detail(
    product_id: int,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("products:read")),
):
    return serialize_product(get_product(db, product_id))


public_router = APIRouter(prefix="/catalog", tags=["catálogo público"])


@public_router.get("/services")
def list_public_services(db: Session = Depends(get_db)):
    services = (
        db.query(Servicio)
        .filter(Servicio.estado == "activo")
        .order_by(Servicio.nombre)
        .all()
    )
    return [serialize_service(service) for service in services]


@public_router.get("/services/{service_id}")
def get_public_service(service_id: int, db: Session = Depends(get_db)):
    service = (
        db.query(Servicio)
        .filter(Servicio.id_servicio == service_id, Servicio.estado == "activo")
        .first()
    )
    if service is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el servicio.")
    return serialize_service(service)


@public_router.get("/products")
def list_public_products(db: Session = Depends(get_db)):
    products = (
        db.query(Producto)
        .filter(Producto.estado == "activo")
        .order_by(Producto.nombre)
        .all()
    )
    return [serialize_product(product) for product in products]


@public_router.get("/products/{product_id}")
def get_public_product(product_id: int, db: Session = Depends(get_db)):
    product = (
        db.query(Producto)
        .filter(Producto.id_producto == product_id, Producto.estado == "activo")
        .first()
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el producto.")
    return serialize_product(product)


@router.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("products:create")),
):
    values = payload.model_dump()
    ensure_unique_catalog_values(db, Producto, values)
    product = Producto(**values)
    assign_catalog_category(db, product, product.categoria, "producto")
    db.add(product)
    try:
        db.commit()
        db.refresh(product)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El código o nombre ya está registrado.") from error
    return serialize_product(product)


@router.patch("/products/{product_id}")
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("products:update")),
):
    product = get_product(db, product_id)
    changes = payload.model_dump(exclude_unset=True)
    ensure_non_nullable_changes(changes, {"descripcion", "imagen_url", "caracteristicas"})
    ensure_unique_catalog_values(db, Producto, changes, current_id=product_id)
    for field, value in changes.items():
        setattr(product, field, value)
    if "categoria" in changes:
        assign_catalog_category(db, product, product.categoria, "producto")
    try:
        db.commit()
        db.refresh(product)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No se pudo actualizar el producto.") from error
    return serialize_product(product)


@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("products:delete")),
):
    product = get_product(db, product_id)
    db.delete(product)
    db.commit()
    return {"message": "El producto fue eliminado correctamente."}


@router.get("/clients")
def list_clients(
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("clients:read")),
):
    clients = (
        db.query(Cliente)
        .options(joinedload(Cliente.usuario))
        .join(Usuario, Usuario.id_usuario == Cliente.id_usuario)
        .join(Rol, Rol.id_rol == Usuario.id_rol)
        .filter(func.lower(Rol.nombre) == "cliente")
        .order_by(Cliente.id_cliente.desc())
        .all()
    )
    return [serialize_client(client) for client in clients]


@router.post("/clients", status_code=status.HTTP_201_CREATED)
def create_client(
    payload: ClientCreate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("clients:create")),
):
    duplicate = db.query(Usuario).filter(
        or_(
            func.lower(Usuario.email) == payload.email,
            Usuario.numero_documento == payload.numero_documento,
        )
    ).first()
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con ese correo o número de documento.",
        )

    role = db.query(Rol).filter(func.lower(Rol.nombre) == "cliente").first()
    if role is None or role.estado != "activo":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El registro de clientes no está disponible.",
        )

    registered_at = datetime.now(timezone.utc).replace(tzinfo=None)
    user = Usuario(
        id_rol=role.id_rol,
        nombres=payload.nombres,
        apellidos=payload.apellidos,
        tipo_documento=payload.tipo_documento,
        numero_documento=payload.numero_documento,
        direccion=payload.direccion,
        telefono=payload.telefono,
        email=payload.email,
        password=hash_password(payload.password),
        estado="activo",
        fecha_registro=registered_at,
    )
    client = Cliente(
        usuario=user,
        tipo_cliente=payload.tipo_cliente,
        razon_social=payload.razon_social,
        observaciones=payload.observaciones,
    )
    db.add_all([user, client])
    try:
        db.flush()
        db.add(
            AceptacionTratamientoDatos(
                id_usuario=user.id_usuario,
                aceptada=True,
                fecha_aceptacion=registered_at,
            )
        )
        db.commit()
        db.refresh(client)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudo registrar el cliente por un dato duplicado.",
        ) from error
    return serialize_client(client)


@router.patch("/clients/{client_id}")
def update_client(
    client_id: int,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("clients:update")),
):
    client = get_client(db, client_id)
    changes = payload.model_dump(exclude_unset=True)
    ensure_non_nullable_changes(changes, {"razon_social", "observaciones"})

    target_type = changes.get("tipo_cliente", client.tipo_cliente)
    target_business_name = changes.get("razon_social", client.razon_social)
    if target_type == "empresa" and not target_business_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La razón social es obligatoria para clientes empresa.",
        )

    for field, value in changes.items():
        setattr(client, field, value)
    try:
        db.commit()
        db.refresh(client)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No se pudo actualizar el cliente.") from error
    return serialize_client(client)


@router.delete("/clients/{client_id}")
def delete_client(
    client_id: int,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("clients:delete")),
):
    client = get_client(db, client_id)
    user = client.usuario
    user_role = db.query(Rol).filter(Rol.id_rol == user.id_rol).first()
    if user_role and user_role.nombre.casefold() == "cliente":
        db.query(AceptacionTratamientoDatos).filter(
            AceptacionTratamientoDatos.id_usuario == user.id_usuario
        ).delete(synchronize_session=False)
        db.delete(user)
    else:
        db.delete(client)
    db.commit()
    return {"message": "El cliente fue eliminado correctamente."}

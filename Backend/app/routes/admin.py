import re
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import hash_password
from ..database import get_db
from ..dependencies import require_any_permission, require_permission
from ..models import (
    AceptacionTratamientoDatos,
    Cliente,
    Producto,
    Rol,
    RolPermiso,
    Servicio,
    Usuario,
)
from ..permissions import ADMIN_ROLE_NAMES, PERMISSIONS, has_permission, is_admin_role, role_permissions
from ..validation import (
    validate_address,
    validate_document_number,
    validate_email,
    validate_name,
    validate_password,
    validate_phone,
)


router = APIRouter(prefix="/admin", tags=["administración"])
ROLE_NAME_PATTERN = re.compile(r"^[\w][\w -]{0,49}$", re.UNICODE)


class UserFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombres: str = Field(min_length=2, max_length=100)
    apellidos: str = Field(min_length=2, max_length=100)
    tipo_documento: Literal["CC", "CE", "TI", "PASAPORTE", "NIT"]
    numero_documento: str = Field(min_length=5, max_length=30)
    direccion: str = Field(min_length=1, max_length=200)
    telefono: str = Field(min_length=1, max_length=30)
    email: str = Field(min_length=3, max_length=150)
    id_rol: int = Field(ge=1)
    estado: Literal["activo", "inactivo", "bloqueado"] = "activo"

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
    def validate_user_address(cls, value: str) -> str:
        return validate_address(value)

    @field_validator("telefono")
    @classmethod
    def validate_user_phone(cls, value: str) -> str:
        return validate_phone(value)

    @field_validator("email")
    @classmethod
    def validate_user_email(cls, value: str) -> str:
        return validate_email(value)


class UserCreate(UserFields):
    password: str = Field(min_length=10, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_user_password(cls, value: str) -> str:
        return validate_password(value)

    @model_validator(mode="after")
    def prevent_personal_password(self):
        terms = re.findall(r"[^\W_]+", f"{self.nombres} {self.apellidos}", re.UNICODE)
        if any(
            term.casefold() in self.password.casefold()
            for term in terms
            if len(term) >= 2 and term.casefold() not in {"de", "la", "las", "los", "del"}
        ):
            raise ValueError("La contraseña no debe incluir el nombre ni el apellido.")
        return self


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombres: str | None = Field(default=None, min_length=2, max_length=100)
    apellidos: str | None = Field(default=None, min_length=2, max_length=100)
    tipo_documento: Literal["CC", "CE", "TI", "PASAPORTE", "NIT"] | None = None
    numero_documento: str | None = Field(default=None, min_length=5, max_length=30)
    direccion: str | None = Field(default=None, min_length=1, max_length=200)
    telefono: str | None = Field(default=None, min_length=1, max_length=30)
    email: str | None = Field(default=None, min_length=3, max_length=150)
    id_rol: int | None = Field(default=None, ge=1)
    estado: Literal["activo", "inactivo", "bloqueado"] | None = None
    password: str | None = Field(default=None, min_length=10, max_length=72)

    @field_validator("nombres", "apellidos")
    @classmethod
    def validate_names(cls, value: str | None) -> str | None:
        return validate_name(value) if value is not None else value

    @field_validator("numero_documento")
    @classmethod
    def validate_document(cls, value: str | None) -> str | None:
        return validate_document_number(value) if value is not None else value

    @field_validator("direccion")
    @classmethod
    def validate_user_address(cls, value: str | None) -> str | None:
        return validate_address(value) if value is not None else value

    @field_validator("telefono")
    @classmethod
    def validate_user_phone(cls, value: str | None) -> str | None:
        return validate_phone(value) if value is not None else value

    @field_validator("email")
    @classmethod
    def validate_user_email(cls, value: str | None) -> str | None:
        return validate_email(value) if value is not None else value

    @field_validator("password")
    @classmethod
    def validate_user_password(cls, value: str | None) -> str | None:
        return validate_password(value) if value is not None else value


class RoleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=2, max_length=50)
    descripcion: str | None = Field(default=None, max_length=255)
    estado: Literal["activo", "inactivo"] = "activo"
    permisos: list[str] = Field(default_factory=list)

    @field_validator("nombre")
    @classmethod
    def validate_role_name(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not 2 <= len(normalized) <= 50:
            raise ValueError("El rol debe tener entre 2 y 50 caracteres.")
        if not ROLE_NAME_PATTERN.fullmatch(normalized):
            raise ValueError("Usa letras, números, espacios o guiones para el nombre del rol.")
        if normalized in ADMIN_ROLE_NAMES:
            raise ValueError("El nombre administrador está reservado.")
        return normalized

    @field_validator("permisos")
    @classmethod
    def validate_role_permissions(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)) or set(values) - set(PERMISSIONS):
            raise ValueError("La lista contiene permisos duplicados o no reconocidos.")
        return values


class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=2, max_length=50)
    descripcion: str | None = Field(default=None, max_length=255)
    estado: Literal["activo", "inactivo"] | None = None

    @field_validator("nombre")
    @classmethod
    def validate_role_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if not 2 <= len(normalized) <= 50:
            raise ValueError("El rol debe tener entre 2 y 50 caracteres.")
        if not ROLE_NAME_PATTERN.fullmatch(normalized):
            raise ValueError("Usa letras, números, espacios o guiones para el nombre del rol.")
        if normalized in ADMIN_ROLE_NAMES:
            raise ValueError("El nombre administrador está reservado.")
        return normalized


class RolePermissionsUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permisos: list[str]

    @field_validator("permisos")
    @classmethod
    def validate_permissions(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("La lista contiene permisos duplicados.")
        unsupported = set(values) - set(PERMISSIONS)
        if unsupported:
            raise ValueError("La lista contiene permisos no reconocidos.")
        return values


def serialize_user(db: Session, user: Usuario) -> dict[str, object]:
    role = db.query(Rol).filter(Rol.id_rol == user.id_rol).first()
    return {
        "id_usuario": user.id_usuario,
        "nombres": user.nombres,
        "apellidos": user.apellidos,
        "tipo_documento": user.tipo_documento,
        "numero_documento": user.numero_documento,
        "direccion": user.direccion,
        "telefono": user.telefono,
        "email": user.email,
        "id_rol": user.id_rol,
        "rol": role.nombre if role else "",
        "estado": user.estado,
        "fecha_registro": user.fecha_registro.isoformat() if user.fecha_registro else None,
    }


def serialize_role(db: Session, role: Rol) -> dict[str, object]:
    users_count = db.query(func.count(Usuario.id_usuario)).filter(Usuario.id_rol == role.id_rol).scalar() or 0
    return {
        "id_rol": role.id_rol,
        "nombre": role.nombre,
        "descripcion": role.descripcion or "",
        "estado": role.estado,
        "cantidad_usuarios": users_count,
        "permisos": role_permissions(db, role),
        "protegido": is_admin_role(role.nombre),
    }


def get_role(db: Session, role_id: int) -> Rol:
    role = db.query(Rol).filter(Rol.id_rol == role_id).first()
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el rol.")
    return role


def get_user(db: Session, user_id: int) -> Usuario:
    user = db.query(Usuario).filter(Usuario.id_usuario == user_id).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No se encontró el usuario.")
    return user


def actor_is_admin(actor: dict[str, object]) -> bool:
    return is_admin_role(str(actor["rol"]))


def ensure_admin_account_access(actor: dict[str, object], user: Usuario, db: Session) -> None:
    role = db.query(Rol).filter(Rol.id_rol == user.id_rol).first()
    if role and is_admin_role(role.nombre) and not actor_is_admin(actor):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo un administrador puede modificar otra cuenta administradora.",
        )


def get_assignable_role(
    db: Session,
    role_id: int,
    actor: dict[str, object],
) -> Rol:
    role = get_role(db, role_id)
    if role.estado != "activo":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se puede asignar un rol inactivo.")
    if not actor_is_admin(actor):
        if is_admin_role(role.nombre) or "permissions:manage" in role_permissions(db, role):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No puedes asignar ese rol.")
        can_assign_roles = has_permission(db, actor, "users:assign_role")
        if not can_assign_roles and role.nombre.casefold() not in {"cliente", "usuario"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para asignar ese rol.",
            )
    return role


def ensure_admin_not_removed(db: Session, user: Usuario, changes: dict[str, object] | None = None) -> None:
    role = db.query(Rol).filter(Rol.id_rol == user.id_rol).first()
    if not role or not is_admin_role(role.nombre) or user.estado != "activo":
        return

    changes = changes or {}
    losing_admin = (
        ("id_rol" in changes and changes["id_rol"] != user.id_rol)
        or ("estado" in changes and changes["estado"] != "activo")
    )
    if not losing_admin:
        return

    active_admins = (
        db.query(func.count(Usuario.id_usuario))
        .join(Rol, Usuario.id_rol == Rol.id_rol)
        .filter(Usuario.estado == "activo", func.lower(Rol.nombre).in_(ADMIN_ROLE_NAMES), Rol.estado == "activo")
        .scalar()
        or 0
    )
    if active_admins <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No puedes retirar el acceso del último administrador activo.",
        )


@router.get("/dashboard")
def dashboard(
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("dashboard:read")),
):
    return {
        "usuarios": db.query(func.count(Usuario.id_usuario)).scalar() or 0,
        "usuarios_activos": db.query(func.count(Usuario.id_usuario)).filter(Usuario.estado == "activo").scalar() or 0,
        "roles": db.query(func.count(Rol.id_rol)).scalar() or 0,
        "roles_activos": db.query(func.count(Rol.id_rol)).filter(Rol.estado == "activo").scalar() or 0,
        "clientes": db.query(func.count(Cliente.id_cliente)).scalar() or 0,
        "servicios": db.query(func.count(Servicio.id_servicio)).scalar() or 0,
        "productos": db.query(func.count(Producto.id_producto)).scalar() or 0,
    }


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("users:read")),
):
    users = db.query(Usuario).order_by(Usuario.id_usuario.desc()).all()
    return [serialize_user(db, user) for user in users]


@router.get("/role-options")
def list_role_options(
    db: Session = Depends(get_db),
    actor: dict[str, object] = Depends(require_any_permission("users:create", "users:update")),
):
    roles = db.query(Rol).filter(Rol.estado == "activo").order_by(Rol.nombre).all()
    if not actor_is_admin(actor):
        can_assign_roles = has_permission(db, actor, "users:assign_role")
        roles = [
            role for role in roles
            if not is_admin_role(role.nombre) and "permissions:manage" not in role_permissions(db, role)
            and (can_assign_roles or role.nombre.casefold() in {"cliente", "usuario"})
        ]
    return [{"id_rol": role.id_rol, "nombre": role.nombre} for role in roles]


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    actor: dict[str, object] = Depends(require_permission("users:create")),
):
    role = get_assignable_role(db, payload.id_rol, actor)
    existing = db.query(Usuario).filter(
        or_(
            func.lower(Usuario.email) == payload.email,
            Usuario.numero_documento == payload.numero_documento,
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo o número de documento.",
        )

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
        estado=payload.estado,
        fecha_registro=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(user)
    try:
        db.flush()
        if role.nombre.casefold() == "cliente":
            db.add(Cliente(id_usuario=user.id_usuario))
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo o número de documento.",
        ) from error
    return serialize_user(db, user)


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    actor: dict[str, object] = Depends(require_permission("users:update")),
):
    user = get_user(db, user_id)
    ensure_admin_account_access(actor, user, db)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se recibieron cambios.")
    if any(value is None for value in changes.values()):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Los campos no pueden ser nulos.")
    if user.id_usuario == actor["id_usuario"] and ("id_rol" in changes or "estado" in changes):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No puedes cambiar tu propio rol o estado desde este panel.",
        )

    ensure_admin_not_removed(db, user, changes)
    if "id_rol" in changes:
        changes["id_rol"] = get_assignable_role(db, int(changes["id_rol"]), actor).id_rol
    target_role_id = int(changes.get("id_rol", user.id_rol))
    target_role = get_role(db, target_role_id)
    target_state = str(changes.get("estado", user.estado))
    if target_state == "activo" and target_role.estado != "activo":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede activar un usuario con un rol inactivo.",
        )

    duplicate_filters = []
    if "email" in changes:
        duplicate_filters.append(func.lower(Usuario.email) == changes["email"])
    if "numero_documento" in changes:
        duplicate_filters.append(Usuario.numero_documento == changes["numero_documento"])
    if duplicate_filters:
        duplicate = db.query(Usuario).filter(
            Usuario.id_usuario != user.id_usuario,
            or_(*duplicate_filters),
        ).first()
        if duplicate:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe un usuario con ese correo o número de documento.",
            )

    if "password" in changes:
        password = changes.pop("password")
        terms = re.findall(r"[^\W_]+", f"{changes.get('nombres', user.nombres)} {changes.get('apellidos', user.apellidos)}", re.UNICODE)
        if any(
            term.casefold() in str(password).casefold()
            for term in terms
            if len(term) >= 2 and term.casefold() not in {"de", "la", "las", "los", "del"}
        ):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="La contraseña no debe incluir el nombre ni el apellido.")
        user.password = hash_password(str(password))

    for field, value in changes.items():
        setattr(user, field, value)
    if target_role.nombre.casefold() == "cliente" and user.cliente is None:
        db.add(Cliente(id_usuario=user.id_usuario))
    user.fecha_actualizacion = datetime.now(timezone.utc).replace(tzinfo=None)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se pudieron guardar los cambios por un dato duplicado.",
        ) from error
    return serialize_user(db, user)


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    actor: dict[str, object] = Depends(require_permission("users:delete")),
):
    user = get_user(db, user_id)
    ensure_admin_account_access(actor, user, db)
    if user.id_usuario == actor["id_usuario"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No puedes eliminar tu propia cuenta.")
    ensure_admin_not_removed(db, user, {"estado": "inactivo"})
    db.query(AceptacionTratamientoDatos).filter(
        AceptacionTratamientoDatos.id_usuario == user.id_usuario
    ).delete(synchronize_session=False)
    db.delete(user)
    db.commit()
    return {"message": "El usuario fue eliminado correctamente."}


@router.get("/roles")
def list_roles(
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("roles:read")),
):
    roles = db.query(Rol).order_by(Rol.id_rol).all()
    return [serialize_role(db, role) for role in roles]


@router.post("/roles", status_code=status.HTTP_201_CREATED)
def create_role(
    payload: RoleCreate,
    db: Session = Depends(get_db),
    actor: dict[str, object] = Depends(require_permission("roles:create")),
):
    if payload.permisos and not has_permission(db, actor, "permissions:manage"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para asignar permisos al rol.",
        )
    duplicate = db.query(Rol).filter(func.lower(Rol.nombre) == payload.nombre).first()
    if duplicate:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe un rol con ese nombre.")
    role = Rol(
        nombre=payload.nombre,
        descripcion=payload.descripcion,
        estado=payload.estado,
        fecha_creacion=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    db.add(role)
    try:
        db.flush()
        db.add_all(
            RolPermiso(id_rol=role.id_rol, permiso=permission)
            for permission in payload.permisos
        )
        db.commit()
        db.refresh(role)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe un rol con ese nombre.") from error
    return serialize_role(db, role)


@router.patch("/roles/{role_id}")
def update_role(
    role_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("roles:update")),
):
    role = get_role(db, role_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se recibieron cambios.")
    if is_admin_role(role.nombre) and changes.get("estado") == "inactivo":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El rol administrador no se puede desactivar.",
        )
    if is_admin_role(role.nombre) and "nombre" in changes:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El nombre del rol administrador no se puede cambiar.",
        )
    if "nombre" in changes:
        duplicate = db.query(Rol).filter(
            Rol.id_rol != role_id,
            func.lower(Rol.nombre) == changes["nombre"],
        ).first()
        if duplicate:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe un rol con ese nombre.")
    for field, value in changes.items():
        setattr(role, field, value)
    try:
        db.commit()
        db.refresh(role)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="No se pudo actualizar el rol.") from error
    return serialize_role(db, role)


@router.put("/roles/{role_id}/permissions")
def update_role_permissions(
    role_id: int,
    payload: RolePermissionsUpdate,
    db: Session = Depends(get_db),
    actor: dict[str, object] = Depends(require_permission("permissions:manage")),
):
    role = get_role(db, role_id)
    if is_admin_role(role.nombre):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El rol administrador siempre conserva todos los permisos.",
        )
    if not actor_is_admin(actor) and "permissions:manage" in payload.permisos:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo un administrador puede asignar el permiso de gestión de permisos.",
        )

    db.query(RolPermiso).filter(RolPermiso.id_rol == role.id_rol).delete(synchronize_session=False)
    db.add_all(
        RolPermiso(id_rol=role.id_rol, permiso=permission)
        for permission in payload.permisos
    )
    db.commit()
    return serialize_role(db, role)


@router.delete("/roles/{role_id}")
def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_permission("roles:delete")),
):
    role = get_role(db, role_id)
    if is_admin_role(role.nombre):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El rol administrador no se puede eliminar.")
    users_count = db.query(func.count(Usuario.id_usuario)).filter(Usuario.id_rol == role.id_rol).scalar() or 0
    if users_count:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar un rol que todavía está asignado a usuarios.",
        )
    db.query(RolPermiso).filter(RolPermiso.id_rol == role.id_rol).delete(synchronize_session=False)
    db.delete(role)
    db.commit()
    return {"message": "El rol fue eliminado correctamente."}

from sqlalchemy.orm import Session

from .models import Rol, RolPermiso


PERMISSIONS = {
    "dashboard:read": "Ver resumen",
    "users:read": "Consultar usuarios",
    "users:create": "Crear usuarios",
    "users:update": "Actualizar usuarios",
    "users:delete": "Eliminar usuarios",
    "users:assign_role": "Asignar roles a usuarios",
    "roles:read": "Consultar roles",
    "roles:create": "Crear roles",
    "roles:update": "Actualizar roles",
    "roles:delete": "Eliminar roles",
    "permissions:manage": "Asignar permisos",
    "clients:read": "Consultar clientes",
    "clients:create": "Crear clientes",
    "clients:update": "Actualizar clientes",
    "clients:delete": "Eliminar clientes",
    "services:read": "Consultar servicios",
    "services:create": "Crear servicios",
    "services:update": "Actualizar servicios",
    "services:delete": "Eliminar servicios",
    "products:read": "Consultar productos",
    "products:create": "Crear productos",
    "products:update": "Actualizar productos",
    "products:delete": "Eliminar productos",
    "orders:read": "Consultar pedidos",
    "orders:update": "Actualizar estado de pedidos",
    "reports:read": "Consultar reportes de ventas",
}
ADMIN_ROLE_NAMES = {"admin", "administrador"}


def is_admin_role(role_name: str) -> bool:
    return role_name.strip().casefold() in ADMIN_ROLE_NAMES


def role_permissions(db: Session, role: Rol) -> list[str]:
    if is_admin_role(role.nombre):
        return sorted(PERMISSIONS)

    return sorted(
        permiso
        for (permiso,) in db.query(RolPermiso.permiso)
        .filter(RolPermiso.id_rol == role.id_rol)
        .all()
    )


def has_permission(db: Session, user: dict[str, object], permission: str) -> bool:
    role = db.query(Rol).filter(Rol.id_rol == user["id_rol"]).first()
    if role is None or role.estado != "activo":
        return False
    if is_admin_role(role.nombre):
        return True

    return (
        db.query(RolPermiso.id_rol_permiso)
        .filter(
            RolPermiso.id_rol == role.id_rol,
            RolPermiso.permiso == permission,
        )
        .first()
        is not None
    )

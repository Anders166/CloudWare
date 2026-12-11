import os
from decimal import Decimal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import (
    Base,
    SessionLocal,
    engine,
    ensure_catalog_schema,
    ensure_ecommerce_schema,
    ensure_payment_order_schema,
    ensure_role_permission_foreign_key,
)
from .models import Cliente, Permiso, Producto, Rol, RolPermiso, Usuario
from .permissions import PERMISSIONS
from .routes import admin, auth, catalogs, chatbot, orders, payments, usuarios


Base.metadata.create_all(bind=engine)
ensure_catalog_schema(engine)
ensure_payment_order_schema(engine)
ensure_ecommerce_schema(engine)


def ensure_permission_catalog() -> None:
    with SessionLocal() as db:
        catalog = {
            permiso.codigo: permiso.descripcion
            for permiso in db.query(Permiso).all()
        }
        for codigo, descripcion in PERMISSIONS.items():
            catalog.setdefault(codigo, descripcion)
        for (codigo,) in db.query(RolPermiso.permiso).distinct().all():
            catalog.setdefault(codigo, "Permiso existente conservado durante la migración")
        for codigo, descripcion in catalog.items():
            if db.query(Permiso.codigo).filter(Permiso.codigo == codigo).first() is None:
                db.add(Permiso(codigo=codigo, descripcion=descripcion))
        db.commit()


def ensure_default_roles() -> None:
    default_roles = {
        "administrador": "Acceso administrativo completo",
        "empleado": "Rol para el personal de la organización",
        "cliente": "Rol predeterminado para clientes registrados",
    }
    with SessionLocal() as db:
        existing_names = {
            nombre.casefold()
            for (nombre,) in db.query(Rol.nombre).all()
        }
        for nombre, descripcion in default_roles.items():
            if nombre not in existing_names:
                db.add(Rol(nombre=nombre, descripcion=descripcion, estado="activo"))
        db.commit()


def ensure_customer_profiles() -> None:
    with SessionLocal() as db:
        customer_user_ids = (
            db.query(Usuario.id_usuario)
            .join(Rol, Rol.id_rol == Usuario.id_rol)
            .filter(Rol.nombre.ilike("cliente"))
            .all()
        )
        existing_ids = {
            id_usuario
            for (id_usuario,) in db.query(Cliente.id_usuario).all()
        }
        db.add_all(
            Cliente(id_usuario=id_usuario)
            for (id_usuario,) in customer_user_ids
            if id_usuario not in existing_ids
        )
        db.commit()


def ensure_demo_catalog() -> None:
    if os.getenv("DEMO_CATALOG_SEED", "false").strip().casefold() not in {"1", "true", "yes"}:
        return
    with SessionLocal() as db:
        if db.query(Producto).filter(Producto.codigo == "DEMO-RAM-001").first() is None:
            db.add(
                Producto(
                    codigo="DEMO-RAM-001",
                    nombre="Memoria RAM de prueba",
                    descripcion="Producto ficticio para validar el simulador de pago.",
                    categoria="Software",
                    caracteristicas="Demostración local\nNo representa un producto real",
                    precio=Decimal("125000.00"),
                    moneda="COP",
                    existencias=10,
                    estado="activo",
                )
            )
            db.commit()


ensure_permission_catalog()
ensure_role_permission_foreign_key()
ensure_default_roles()
ensure_customer_profiles()
ensure_demo_catalog()

app= FastAPI(
    title="API proyecto React",
    version= "1.0.0"
)

frontend_base_url = os.getenv(
    "FRONTEND_BASE_URL",
    "http://localhost:5173",
).strip().rstrip("/")
if frontend_base_url and not frontend_base_url.startswith(("http://", "https://")):
    frontend_base_url = f"https://{frontend_base_url}"

cors_origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,https://localhost:5173",
    ).split(",")
    if origin.strip()
]
cors_origins.append("https://cloudware-anders166-20261208-web.onrender.com")
cors_origins = [
    origin
    if origin.startswith(("http://", "https://"))
    else f"https://{origin}"
    for origin in cors_origins
]
if frontend_base_url and frontend_base_url not in cors_origins:
    cors_origins.append(frontend_base_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    usuarios.router
)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(catalogs.router)
app.include_router(catalogs.public_router)
app.include_router(chatbot.router)
app.include_router(payments.router)
app.include_router(orders.router)

@app.get("/")
def inicio():
    return {
        "success":True,
        "message": "API funcionando correctamente"
    }
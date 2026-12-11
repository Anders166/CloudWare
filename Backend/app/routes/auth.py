import re
import os
import hashlib
import logging
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from typing import Literal
from unicodedata import category

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    hash_password,
    verify_password,
)
from ..database import get_db
from ..email_service import (
    EmailConfigurationError,
    get_frontend_base_url,
    get_smtp_settings,
    send_password_recovery_email,
)
from ..models import (
    AceptacionTratamientoDatos,
    Cliente,
    PasswordResetToken,
    Rol,
    Usuario,
)
from ..permissions import role_permissions
from ..validation import validate_password


router = APIRouter(prefix="/auth", tags=["autenticación"])
bearer_scheme = HTTPBearer(auto_error=False)
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
logger = logging.getLogger(__name__)
PASSWORD_RESET_TOKEN_MINUTES = 30


def password_recovery_simulator_enabled() -> bool:
    value = os.getenv("PASSWORD_RECOVERY_SIMULATOR", "false").strip().casefold()
    return value in {"1", "true", "yes"}


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Ingresa un correo electrónico válido.")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("La contraseña no puede superar 72 bytes.")
        return value


class PasswordRecoveryRequest(BaseModel):
    email: str = Field(min_length=3, max_length=150)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Ingresa un correo electrónico válido.")
        return normalized


class PasswordResetRequest(BaseModel):
    token: str = Field(min_length=32, max_length=128)
    password: str = Field(min_length=10, max_length=72)

    @field_validator("password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return validate_password(value)


class RegisterRequest(LoginRequest):
    password: str = Field(min_length=10, max_length=72)
    nombres: str = Field(min_length=2, max_length=100)
    apellidos: str = Field(min_length=2, max_length=100)
    tipo_documento: Literal["CC", "CE", "TI", "PASAPORTE", "NIT"]
    numero_documento: str = Field(min_length=5, max_length=30)
    direccion: str = Field(min_length=1, max_length=200)
    telefono: str = Field(min_length=1, max_length=30)
    acepta_tratamiento_datos: Literal[True]

    @field_validator("nombres", "apellidos", "numero_documento", mode="before")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("direccion", "telefono", mode="before")
    @classmethod
    def strip_contact_text(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value

    @model_validator(mode="after")
    def validate_registration_password(self):
        password = self.password
        requirements = (
            (len(password) >= 10, "La contraseña debe tener al menos 10 caracteres."),
            (any(character.isupper() for character in password), "La contraseña debe incluir una letra mayúscula."),
            (any(character.islower() for character in password), "La contraseña debe incluir una letra minúscula."),
            (any(character in "0123456789" for character in password), "La contraseña debe incluir un número."),
            (
                any(category(character)[0] in {"P", "S"} for character in password),
                "La contraseña debe incluir un carácter especial.",
            ),
        )
        for is_valid, message in requirements:
            if not is_valid:
                raise ValueError(message)

        personal_terms = re.findall(r"[^\W_]+", f"{self.nombres} {self.apellidos}", re.UNICODE)
        normalized_password = password.casefold()
        if any(
            term.casefold() in normalized_password
            for term in personal_terms
            if len(term) >= 2 and term.casefold() not in {"de", "la", "las", "los", "del"}
        ):
            raise ValueError("La contraseña no puede incluir el nombre ni el apellido.")
        return self


def user_payload(user: Usuario, role: Rol, db: Session) -> dict:
    return {
        "id_usuario": user.id_usuario,
        "nombres": user.nombres,
        "apellidos": user.apellidos,
        "email": user.email,
        "id_rol": role.id_rol,
        "rol": role.nombre,
        "permisos": role_permissions(db, role),
    }


def require_active_role(db: Session, user: Usuario) -> Rol:
    role = db.query(Rol).filter(Rol.id_rol == user.id_rol).first()
    if user.estado != "activo" or role is None or role.estado != "activo":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La cuenta está inactiva o no tiene un rol habilitado.",
        )
    return role


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing_user = db.query(Usuario).filter(
        or_(
            func.lower(Usuario.email) == payload.email,
            Usuario.numero_documento == payload.numero_documento,
        )
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con ese correo o número de documento.",
        )

    role = db.query(Rol).filter(func.lower(Rol.nombre) == "cliente").first()
    if role is None:
        role = Rol(
            nombre="cliente",
            descripcion="Rol predeterminado para clientes registrados",
            estado="activo",
        )
        db.add(role)
        db.flush()
    elif role.estado != "activo":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El registro no está disponible en este momento.",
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
    db.add(user)
    try:
        db.flush()
        db.add(Cliente(id_usuario=user.id_usuario))
        db.add(
            AceptacionTratamientoDatos(
                id_usuario=user.id_usuario,
                aceptada=True,
                fecha_aceptacion=registered_at,
            )
        )
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta con ese correo o número de documento.",
        ) from error

    return {"message": "Cuenta creada correctamente.", "user": user_payload(user, role, db)}


@router.post("/recover-password")
def recover_password(
    payload: PasswordRecoveryRequest,
    db: Session = Depends(get_db),
):
    simulator_enabled = password_recovery_simulator_enabled()
    smtp_settings = None
    try:
        frontend_base_url = get_frontend_base_url()
        if not simulator_enabled:
            smtp_settings = get_smtp_settings()
    except EmailConfigurationError as error:
        logger.warning("Configuración de recuperación inválida: %s", error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El servicio de recuperación no está configurado.",
        ) from error

    user = db.query(Usuario).filter(
        func.lower(Usuario.email) == payload.email,
        Usuario.estado == "activo",
    ).first()
    if user is not None:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        recent_token = db.query(PasswordResetToken.id).filter(
            PasswordResetToken.id_usuario == user.id_usuario,
            PasswordResetToken.created_at > now - timedelta(seconds=60),
        ).first()
        if recent_token is not None and not simulator_enabled:
            return {
                "message": (
                    "Si el correo corresponde a una cuenta activa, recibirás instrucciones "
                    "para recuperar tu contraseña."
                )
            }

        raw_token = secrets.token_urlsafe(32)
        token = PasswordResetToken(
            id_usuario=user.id_usuario,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(minutes=PASSWORD_RESET_TOKEN_MINUTES),
            created_at=now,
        )
        db.add(token)
        db.commit()
        db.refresh(token)

        reset_link = f"{frontend_base_url}/restablecer-contrasena#token={raw_token}"
        if simulator_enabled:
            db.query(PasswordResetToken).filter(
                PasswordResetToken.id_usuario == user.id_usuario,
                PasswordResetToken.id != token.id,
                PasswordResetToken.used_at.is_(None),
            ).update({"used_at": now}, synchronize_session=False)
            db.commit()
            return {
                "message": (
                    "Modo demostración: usa el enlace siguiente para restablecer "
                    "la contraseña."
                ),
                "simulated": True,
                "reset_link": reset_link,
            }
        try:
            send_password_recovery_email(smtp_settings, user.email, reset_link)
        except (OSError, smtplib.SMTPException):
            logger.exception("No se pudo enviar el correo de recuperación.")
            token.used_at = now
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="No fue posible enviar el correo de recuperación. Inténtalo más tarde.",
            )

        db.query(PasswordResetToken).filter(
            PasswordResetToken.id_usuario == user.id_usuario,
            PasswordResetToken.id != token.id,
            PasswordResetToken.used_at.is_(None),
        ).update({"used_at": now}, synchronize_session=False)
        db.commit()

    return {
        "message": (
            "Si el correo corresponde a una cuenta activa, recibirás instrucciones "
            "para recuperar tu contraseña."
        )
    }


@router.post("/reset-password")
def reset_password(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    token_hash = hashlib.sha256(payload.token.encode("utf-8")).hexdigest()
    reset_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == token_hash,
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > now,
    ).with_for_update().first()
    if reset_token is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El enlace de recuperación no es válido o ha expirado.",
        )

    user = db.query(Usuario).filter(
        Usuario.id_usuario == reset_token.id_usuario,
        Usuario.estado == "activo",
    ).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El enlace de recuperación no es válido o ha expirado.",
        )

    personal_terms = re.findall(
        r"[^\W_]+",
        f"{user.nombres} {user.apellidos}",
        re.UNICODE,
    )
    if any(
        term.casefold() in payload.password.casefold()
        for term in personal_terms
        if len(term) >= 2 and term.casefold() not in {"de", "la", "las", "los", "del"}
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La contraseña no puede incluir el nombre ni el apellido.",
        )

    updated = db.query(PasswordResetToken).filter(
        PasswordResetToken.id == reset_token.id,
        PasswordResetToken.used_at.is_(None),
        PasswordResetToken.expires_at > now,
    ).update({"used_at": now}, synchronize_session=False)
    if updated != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El enlace de recuperación no es válido o ha expirado.",
        )

    db.query(PasswordResetToken).filter(
        PasswordResetToken.id_usuario == user.id_usuario,
        PasswordResetToken.id != reset_token.id,
        PasswordResetToken.used_at.is_(None),
    ).update({"used_at": now}, synchronize_session=False)
    user.password = hash_password(payload.password)
    db.commit()
    return {"message": "La contraseña se actualizó correctamente."}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(Usuario).filter(func.lower(Usuario.email) == payload.email).first()
    if user is None or not verify_password(payload.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    bootstrap_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    if bootstrap_email and payload.email == bootstrap_email:
        administrator_role = db.query(Rol).filter(
            func.lower(Rol.nombre) == "administrador"
        ).first()
        if administrator_role is None or administrator_role.estado != "activo":
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="El rol administrador no está habilitado.",
            )
        user.id_rol = administrator_role.id_rol

    role = require_active_role(db, user)
    user.ultimo_acceso = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()

    return {
        "access_token": create_access_token(user.email, user.id_usuario, role.id_rol),
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        "user": user_payload(user, role, db),
    }


@router.get("/me")
def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    return authenticated_user(credentials, db)


def optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if credentials is None:
        return None
    return authenticated_user(credentials, db)


def authenticated_user(
    credentials: HTTPAuthorizationCredentials | None,
    db: Session,
):
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="La sesión no es válida o ha expirado.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["uid"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise unauthorized

    user = db.query(Usuario).filter(Usuario.id_usuario == user_id).first()
    if user is None:
        raise unauthorized

    role = require_active_role(db, user)
    return user_payload(user, role, db)
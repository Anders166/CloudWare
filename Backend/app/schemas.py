from datetime import datetime
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict
)

class UsuarioCreate(BaseModel):
    nombres: str = Field(min_length=2, max_length=100)
    apellidos: str = Field(min_length=2, max_length=100)
    tipo_documento: str = Field (max_length=30)
    numero_documento: str = Field(min_length=5, max_length=30)
    direccion: str | None = Field(default=None, max_length=200)
    telefono: str | None = Field(default=None, max_length=30)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

class UsuarioRepsonse(BaseModel):
    id_usuario:int
    id_rol: int
    nombres: str
    apellidos: str 
    tipo_documento: str
    numero_documento: str
    direccion: str | None
    telefono: str | None
    email: EmailStr
    foto: str | None
    estado: str
    ultimo_acceso: datetime | None
    fecha_registro: datetime | None
    fecha_actualizacion: datetime | None
    model_config = ConfigDict (
        from_attributes = True
    )
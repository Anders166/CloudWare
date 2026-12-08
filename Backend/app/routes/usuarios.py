from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .auth import current_user
from ..database import get_db
from ..models import Usuario


router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.get("/")
def listar_usuarios(
    db: Session = Depends(get_db),
    authenticated_user: dict[str, str | int] = Depends(current_user),
) -> list[dict[str, str | int]]:
    if str(authenticated_user["rol"]).lower() not in {"admin", "administrador"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para consultar la lista de usuarios.",
        )

    users = db.query(Usuario).all()
    return [
        {
            "id_usuario": user.id_usuario,
            "nombres": user.nombres,
            "apellidos": user.apellidos,
            "email": user.email,
            "id_rol": user.id_rol,
            "estado": user.estado,
        }
        for user in users
    ]
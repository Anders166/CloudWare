from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from .database import get_db
from .permissions import has_permission
from .routes.auth import current_user


def require_permission(permission: str):
    def dependency(
        user: dict[str, object] = Depends(current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        if not has_permission(db, user, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para realizar esta operación.",
            )
        return user

    return dependency


def require_any_permission(*permissions: str):
    def dependency(
        user: dict[str, object] = Depends(current_user),
        db: Session = Depends(get_db),
    ) -> dict[str, object]:
        if not any(has_permission(db, user, permission) for permission in permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para realizar esta operación.",
            )
        return user

    return dependency

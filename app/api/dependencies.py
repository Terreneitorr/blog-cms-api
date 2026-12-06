"""Raíz de composición: el ÚNICO lugar de la API que une puertos con adaptadores concretos.

Si mañana el repositorio pasa a otra base de datos, solo cambia `get_post_service`.
"""

from typing import Annotated

from fastapi import Cookie, Depends
from sqlalchemy.orm import Session

from app.application.services import AuthService, PostService
from app.infrastructure.config import Settings, get_settings
from app.infrastructure.db import get_db
from app.infrastructure.post_repository import SqlAlchemyPostRepository
from app.infrastructure.session_tokens import HmacSesiones

COOKIE_NAME = "cms_session"


def get_post_service(db: Annotated[Session, Depends(get_db)]) -> PostService:
    return PostService(SqlAlchemyPostRepository(db))


def get_auth_service(settings: Annotated[Settings, Depends(get_settings)]) -> AuthService:
    sesiones = HmacSesiones(settings.session_secret, settings.session_hours)
    return AuthService(sesiones, settings.admin_password)


def require_session(
    auth: Annotated[AuthService, Depends(get_auth_service)],
    cms_session: Annotated[str | None, Cookie()] = None,
) -> None:
    """Dependencia: corta con 401 si no hay una sesión vigente."""
    auth.exigir_sesion(cms_session)

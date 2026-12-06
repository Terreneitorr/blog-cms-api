from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.dependencies import COOKIE_NAME, get_auth_service
from app.api.schemas import ErrorOut, LoginIn, OkOut
from app.application.services import AuthService
from app.infrastructure.config import Settings, get_settings

router = APIRouter(prefix="/api/v1/admin", tags=["Sesión"])


@router.post(
    "/login",
    response_model=OkOut,
    summary="Iniciar sesión",
    description="Compara `password` con la del administrador. Si es correcta, "
    "entrega la cookie de sesión `cms_session` (httpOnly, 8 h).",
    responses={
        400: {"model": ErrorOut, "description": "Body inválido"},
        401: {"model": ErrorOut, "description": "Contraseña incorrecta"},
    },
)
def login(
    datos: LoginIn,
    response: Response,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> OkOut:
    token = auth.iniciar_sesion(datos.password)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=settings.session_hours * 3600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    return OkOut()


@router.post(
    "/logout",
    response_model=OkOut,
    summary="Cerrar sesión",
    description="Borra la cookie de sesión. No exige sesión previa.",
)
def logout(response: Response) -> OkOut:
    response.delete_cookie(COOKIE_NAME, path="/")
    return OkOut()

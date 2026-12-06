"""Routers delgados: traducen HTTP a llamadas al servicio y el resultado a JSON. Sin SQL ni reglas."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response

from app.api.dependencies import get_post_service, require_session
from app.api.schemas import (
    ErrorOut,
    OkOut,
    PostCreadoOut,
    PostIn,
    PostListOut,
    PostOut,
    PostUpdate,
)
from app.application.services import PostService
from app.domain.post import CambiosPost, NuevoPost, Post

# La dependencia a nivel de router protege TODAS las rutas de posts con la sesión.
router = APIRouter(
    prefix="/api/v1/admin/posts",
    tags=["Posts"],
    dependencies=[Depends(require_session)],
)

Servicio = Annotated[PostService, Depends(get_post_service)]

NO_AUTORIZADO = {401: {"model": ErrorOut, "description": "Sin sesión válida"}}
NO_ENCONTRADO = {404: {"model": ErrorOut, "description": "No existe ese post"}}
BODY_INVALIDO = {400: {"model": ErrorOut, "description": "Body inválido"}}


@router.get(
    "",
    response_model=PostListOut,
    summary="Listar posts (incluye borradores)",
    responses={**NO_AUTORIZADO, **BODY_INVALIDO},
)
def listar_posts(
    posts: Servicio,
    published: Annotated[bool | None, Query(description="true = publicados, false = borradores")] = None,
    tag: Annotated[str | None, Query(description="Filtra por etiqueta")] = None,
) -> PostListOut:
    encontrados = posts.listar(publicado=published, tag=tag)
    return PostListOut(data=encontrados, total=len(encontrados))


@router.post(
    "",
    status_code=201,
    response_model=PostCreadoOut,
    summary="Crear post",
    responses={**NO_AUTORIZADO, **BODY_INVALIDO},
)
def crear_post(datos: PostIn, response: Response, posts: Servicio) -> PostCreadoOut:
    creado = posts.crear(NuevoPost(**datos.model_dump()))
    response.headers["Location"] = f"/api/v1/admin/posts/{creado.slug}"
    return PostCreadoOut(slug=creado.slug)


@router.get(
    "/{slug}",
    response_model=PostOut,
    summary="Ver un post (aunque sea borrador)",
    responses={**NO_AUTORIZADO, **NO_ENCONTRADO},
)
def ver_post(slug: str, posts: Servicio) -> Post:
    return posts.obtener(slug)


@router.put(
    "/{slug}",
    response_model=OkOut,
    summary="Editar un post",
    description="Reemplaza los campos editables. El `slug` es inmutable y no se envía.",
    responses={**NO_AUTORIZADO, **NO_ENCONTRADO, **BODY_INVALIDO},
)
def editar_post(slug: str, datos: PostUpdate, posts: Servicio) -> OkOut:
    posts.editar(slug, CambiosPost(**datos.model_dump()))
    return OkOut()


@router.delete(
    "/{slug}",
    response_model=OkOut,
    summary="Eliminar un post",
    responses={**NO_AUTORIZADO, **NO_ENCONTRADO},
)
def eliminar_post(slug: str, posts: Servicio) -> OkOut:
    posts.eliminar(slug)
    return OkOut()

"""Lectura pública para el sitio: solo posts publicados, sin sesión y sin escritura."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_post_service
from app.api.schemas import ErrorOut, PostListOut, PostOut
from app.application.services import PostService
from app.domain.post import Post

router = APIRouter(prefix="/api/v1/posts", tags=["Público (lectura)"])

Servicio = Annotated[PostService, Depends(get_post_service)]


@router.get("", response_model=PostListOut, summary="Listar posts publicados")
def listar_publicados(
    posts: Servicio,
    tag: Annotated[str | None, Query(description="Filtra por etiqueta")] = None,
) -> PostListOut:
    encontrados = posts.listar(publicado=True, tag=tag)
    return PostListOut(data=encontrados, total=len(encontrados))


@router.get(
    "/{slug}",
    response_model=PostOut,
    summary="Ver un post publicado",
    responses={404: {"model": ErrorOut, "description": "No existe o es borrador"}},
)
def ver_publicado(slug: str, posts: Servicio) -> Post:
    return posts.obtener_publicado(slug)

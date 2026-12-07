"""Casos de uso. Orquestan el dominio a través de los puertos; no conocen HTTP ni SQL."""

import hmac
from collections.abc import Callable
from datetime import UTC, datetime

from app.application.ports import EmisorDeSesion, PostRepository
from app.domain.errors import CredencialesInvalidas, PostNoEncontrado, SesionInvalida
from app.domain.post import CambiosPost, NuevoPost, Post


def _ahora_utc() -> datetime:
    return datetime.now(UTC)


class PostService:
    def __init__(self, posts: PostRepository, ahora: Callable[[], datetime] = _ahora_utc):
        self._posts = posts
        self._ahora = ahora  # inyectable: las pruebas controlan el reloj

    def listar(self, *, publicado: bool | None = None, tag: str | None = None) -> list[Post]:
        return self._posts.listar(publicado=publicado, tag=tag)

    def obtener(self, slug: str) -> Post:
        post = self._posts.obtener(slug)
        if post is None:
            raise PostNoEncontrado(slug)
        return post

    def obtener_publicado(self, slug: str) -> Post:
        """Para lectores: un borrador se comporta como si no existiera."""
        post = self.obtener(slug)
        if not post.published:
            raise PostNoEncontrado(slug)
        return post

    def crear(self, datos: NuevoPost) -> Post:
        return self._posts.agregar(Post.crear(datos, self._ahora()))

    def editar(self, slug: str, cambios: CambiosPost) -> Post:
        post = self.obtener(slug)
        post.editar(cambios, self._ahora())
        self._posts.guardar(post)
        return post

    def eliminar(self, slug: str) -> None:
        if not self._posts.eliminar(slug):
            raise PostNoEncontrado(slug)


class AuthService:
    def __init__(self, sesiones: EmisorDeSesion, password_admin: str):
        self._sesiones = sesiones
        self._password = password_admin

    def iniciar_sesion(self, password: str) -> str:
        # compare_digest evita filtrar información por tiempos de comparación.
        if not hmac.compare_digest(password.encode(), self._password.encode()):
            raise CredencialesInvalidas()
        return self._sesiones.emitir()

    def exigir_sesion(self, token: str | None) -> None:
        if not self._sesiones.es_vigente(token):
            raise SesionInvalida()

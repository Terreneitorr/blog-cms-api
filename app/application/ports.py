"""Puertos: lo que la aplicación necesita del mundo exterior, descrito como interfaces.

La infraestructura los implementa (adaptadores); los servicios solo conocen estos contratos.
"""

from typing import Protocol

from app.domain.post import Post


class PostRepository(Protocol):
    def listar(self, *, publicado: bool | None = None, tag: str | None = None) -> list[Post]:
        """Más recientes primero (fecha desc., id desc.)."""

    def obtener(self, slug: str) -> Post | None: ...

    def agregar(self, post: Post) -> Post:
        """Guarda un post nuevo y lo devuelve con su `id`. Lanza SlugDuplicado si el slug existe."""

    def guardar(self, post: Post) -> None:
        """Persiste los cambios de un post ya existente."""

    def eliminar(self, slug: str) -> bool:
        """True si existía y se borró; False si no existía."""


class EmisorDeSesion(Protocol):
    def emitir(self) -> str:
        """Crea un token de sesión nuevo."""

    def es_vigente(self, token: str | None) -> bool: ...

"""Repositorio falso en memoria: prueba que el servicio funciona SIN base de datos."""

from copy import deepcopy

from app.domain.errors import SlugDuplicado
from app.domain.post import Post


class FakePostRepository:
    def __init__(self):
        self._por_slug: dict[str, Post] = {}
        self._siguiente_id = 1

    def listar(self, *, publicado=None, tag=None):
        posts = list(self._por_slug.values())
        if publicado is not None:
            posts = [p for p in posts if p.published == publicado]
        if tag:
            posts = [p for p in posts if tag.strip().lower() in p.tags]
        return sorted(deepcopy(posts), key=lambda p: (p.date, p.id), reverse=True)

    def obtener(self, slug):
        p = self._por_slug.get(slug)
        return deepcopy(p) if p else None

    def agregar(self, post):
        if post.slug in self._por_slug:
            raise SlugDuplicado(post.slug)
        post.id = self._siguiente_id
        self._siguiente_id += 1
        self._por_slug[post.slug] = deepcopy(post)
        return deepcopy(post)

    def guardar(self, post):
        self._por_slug[post.slug] = deepcopy(post)

    def eliminar(self, slug):
        return self._por_slug.pop(slug, None) is not None

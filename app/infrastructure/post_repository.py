"""Adaptador: implementa el puerto PostRepository con SQLAlchemy."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.errors import SlugDuplicado
from app.domain.post import Post
from app.infrastructure.orm import PostModel

_CAMPOS = (
    "slug",
    "title",
    "excerpt",
    "content",
    "image",
    "published",
    "reading_time",
    "date",
    "created_at",
    "updated_at",
)


def _a_dominio(m: PostModel) -> Post:
    return Post(id=m.id, tags=list(m.tags), **{c: getattr(m, c) for c in _CAMPOS})


class SqlAlchemyPostRepository:
    """Una operación = una transacción: cada método confirma (commit) al terminar."""

    def __init__(self, db: Session):
        self._db = db

    def _modelo(self, slug: str) -> PostModel | None:
        return self._db.scalar(select(PostModel).where(PostModel.slug == slug))

    def listar(self, *, publicado: bool | None = None, tag: str | None = None) -> list[Post]:
        consulta = select(PostModel).order_by(PostModel.date.desc(), PostModel.id.desc())
        if publicado is not None:
            consulta = consulta.where(PostModel.published == publicado)
        posts = [_a_dominio(m) for m in self._db.scalars(consulta)]
        if tag:
            # Filtro en Python: funciona igual en SQLite (JSON) y Postgres (text[]).
            posts = [p for p in posts if tag.strip().lower() in p.tags]
        return posts

    def obtener(self, slug: str) -> Post | None:
        m = self._modelo(slug)
        return _a_dominio(m) if m else None

    def agregar(self, post: Post) -> Post:
        m = PostModel(tags=list(post.tags), **{c: getattr(post, c) for c in _CAMPOS})
        self._db.add(m)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise SlugDuplicado(post.slug) from None
        return _a_dominio(m)

    def guardar(self, post: Post) -> None:
        m = self._modelo(post.slug)
        if m is None:
            return
        for campo in _CAMPOS:
            setattr(m, campo, getattr(post, campo))
        m.tags = list(post.tags)
        self._db.commit()

    def eliminar(self, slug: str) -> bool:
        m = self._modelo(slug)
        if m is None:
            return False
        self._db.delete(m)
        self._db.commit()
        return True

"""Entidad Post y sus reglas (Bloques 3 y 4 del diseño). Python puro: sin FastAPI ni SQLAlchemy.

Las reglas viven aquí y no en los esquemas HTTP, así valen igual si mañana el post se
crea desde un script o una cola y no desde la API.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime

from app.domain.errors import DatoInvalido

SLUG_REGEX = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"  # kebab-case
_SLUG = re.compile(SLUG_REGEX)

MAX_SLUG = 120
MAX_TITULO = 120
MAX_EXTRACTO = 200
MAX_IMAGEN = 300
MAX_LECTURA = 30


def normalizar_tags(tags: Iterable[str]) -> list[str]:
    """Minúsculas, sin espacios sobrantes, sin vacías ni repetidas (conserva el orden)."""
    limpias = [t.strip().lower() for t in tags if t.strip()]
    return list(dict.fromkeys(limpias))


@dataclass(kw_only=True)
class CambiosPost:
    """Campos editables de un post. El slug NO está aquí: es inmutable."""

    title: str
    excerpt: str
    content: str
    tags: list[str] = field(default_factory=list)
    image: str | None = None
    published: bool = True
    reading_time: str = ""

    def __post_init__(self) -> None:
        self.tags = normalizar_tags(self.tags)
        self._validar()

    def _validar(self) -> None:
        if not 1 <= len(self.title) <= MAX_TITULO:
            raise DatoInvalido(f"'title' debe tener entre 1 y {MAX_TITULO} caracteres.")
        if not 1 <= len(self.excerpt) <= MAX_EXTRACTO:
            raise DatoInvalido(f"'excerpt' debe tener entre 1 y {MAX_EXTRACTO} caracteres.")
        if not self.content:
            raise DatoInvalido("'content' no puede estar vacío.")
        if self.image is not None and len(self.image) > MAX_IMAGEN:
            raise DatoInvalido(f"'image' no puede pasar de {MAX_IMAGEN} caracteres.")
        if len(self.reading_time) > MAX_LECTURA:
            raise DatoInvalido(f"'readingTime' no puede pasar de {MAX_LECTURA} caracteres.")


@dataclass(kw_only=True)
class NuevoPost(CambiosPost):
    """Alta de un post: agrega el slug."""

    slug: str

    def _validar(self) -> None:
        if not 1 <= len(self.slug) <= MAX_SLUG or not _SLUG.match(self.slug):
            raise DatoInvalido("'slug' debe estar en kebab-case (minúsculas, números y guiones).")
        super()._validar()


@dataclass(kw_only=True)
class Post:
    slug: str
    title: str
    excerpt: str
    content: str
    tags: list[str]
    image: str | None
    published: bool
    reading_time: str
    date: datetime
    created_at: datetime
    updated_at: datetime
    id: int | None = None  # lo asigna el repositorio al guardar por primera vez

    @classmethod
    def crear(cls, datos: NuevoPost, ahora: datetime) -> "Post":
        return cls(
            slug=datos.slug,
            title=datos.title,
            excerpt=datos.excerpt,
            content=datos.content,
            tags=list(datos.tags),
            image=datos.image,
            published=datos.published,
            reading_time=datos.reading_time,
            date=ahora,
            created_at=ahora,
            updated_at=ahora,
        )

    def editar(self, cambios: CambiosPost, ahora: datetime) -> None:
        """Reemplaza los campos editables. slug, id, date y created_at no se tocan."""
        self.title = cambios.title
        self.excerpt = cambios.excerpt
        self.content = cambios.content
        self.tags = list(cambios.tags)
        self.image = cambios.image
        self.published = cambios.published
        self.reading_time = cambios.reading_time
        self.updated_at = ahora

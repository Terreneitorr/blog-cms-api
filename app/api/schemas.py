"""Esquemas Pydantic. Corresponden a los Bloques 4 y 5 del diseño preliminar.

Los de entrada rechazan campos desconocidos: así, intentar enviar un campo de
solo lectura (id, date...) o cambiar el slug (inmutable) produce un 400 claro
en lugar de ignorarse en silencio.
"""

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.post import (
    MAX_EXTRACTO,
    MAX_IMAGEN,
    MAX_LECTURA,
    MAX_SLUG,
    MAX_TITULO,
    SLUG_REGEX,
    normalizar_tags,
)

# El contrato usa camelCase en el JSON (readingTime) y snake_case en la BD.
_CAMEL = dict(validate_by_name=True, validate_by_alias=True)


# ---------- Entrada ----------
class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1)


class PostBase(BaseModel):
    """Campos editables de un post (los que acepta el PUT)."""

    model_config = ConfigDict(extra="forbid", **_CAMEL)

    title: str = Field(min_length=1, max_length=MAX_TITULO)
    excerpt: str = Field(min_length=1, max_length=MAX_EXTRACTO)
    content: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    image: str | None = Field(default=None, max_length=MAX_IMAGEN)
    published: bool = True
    reading_time: str = Field(default="", max_length=MAX_LECTURA, alias="readingTime")

    @field_validator("tags")
    @classmethod
    def normalizar_tags(cls, tags: list[str]) -> list[str]:
        return normalizar_tags(tags)  # la regla vive en el dominio


class PostIn(PostBase):
    """Alta de un post: agrega el slug, que queda inmutable tras crearse."""

    slug: str = Field(min_length=1, max_length=MAX_SLUG, pattern=SLUG_REGEX)


class PostUpdate(PostBase):
    """Edición: igual que PostBase; el slug no puede enviarse."""


# ---------- Salida ----------
class PostResumen(BaseModel):
    """Vista de listado: no incluye `content` (response_model lo filtra)."""

    model_config = ConfigDict(from_attributes=True, **_CAMEL)

    id: int
    slug: str
    title: str
    excerpt: str
    tags: list[str]
    image: str | None
    published: bool
    date: datetime
    reading_time: str = Field(alias="readingTime")
    created_at: datetime
    updated_at: datetime

    @field_validator("date", "created_at", "updated_at")
    @classmethod
    def siempre_utc(cls, valor: datetime) -> datetime:
        # SQLite devuelve fechas sin zona horaria; Postgres las devuelve con ella.
        # Se unifica para que el JSON siempre indique UTC (…+00:00).
        return valor.replace(tzinfo=UTC) if valor.tzinfo is None else valor


class PostOut(PostResumen):
    content: str


class PostListOut(BaseModel):
    data: list[PostResumen]
    total: int


class OkOut(BaseModel):
    ok: bool = True


class PostCreadoOut(OkOut):
    slug: str


class ErrorOut(BaseModel):
    error: str
    status: int

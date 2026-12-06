"""El adaptador SQLAlchemy cumple el mismo contrato que el repositorio falso (SQLite en memoria)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.domain.errors import SlugDuplicado
from app.domain.post import NuevoPost, Post
from app.infrastructure.db import Base
from app.infrastructure.post_repository import SqlAlchemyPostRepository

T0 = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
def repo():
    from app.infrastructure import orm  # noqa: F401

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as db:
        yield SqlAlchemyPostRepository(db)


def post(slug, minutos=0, **kw):
    datos = NuevoPost(slug=slug, title="T", excerpt="E", content="C", **kw)
    return Post.crear(datos, T0 + timedelta(minutes=minutos))


def test_agregar_asigna_id_y_obtener_lo_devuelve(repo):
    creado = repo.agregar(post("uno", tags=["api"]))
    assert creado.id is not None
    leido = repo.obtener("uno")
    assert leido.tags == ["api"] and leido.title == "T"


def test_obtener_inexistente_devuelve_none(repo):
    assert repo.obtener("nada") is None


def test_slug_duplicado_lanza_error_de_dominio_y_la_sesion_sigue_usable(repo):
    repo.agregar(post("uno"))
    with pytest.raises(SlugDuplicado):
        repo.agregar(post("uno"))
    assert repo.obtener("uno") is not None


def test_guardar_persiste_cambios(repo):
    p = repo.agregar(post("uno"))
    p.title = "Cambiado"
    repo.guardar(p)
    assert repo.obtener("uno").title == "Cambiado"


def test_eliminar(repo):
    repo.agregar(post("uno"))
    assert repo.eliminar("uno") is True
    assert repo.eliminar("uno") is False


def test_listar_orden_y_filtros(repo):
    repo.agregar(post("viejo", 0, tags=["x"]))
    repo.agregar(post("nuevo", 5, tags=["x", "y"], published=False))
    assert [p.slug for p in repo.listar()] == ["nuevo", "viejo"]
    assert [p.slug for p in repo.listar(publicado=True)] == ["viejo"]
    assert [p.slug for p in repo.listar(tag="Y")] == ["nuevo"]

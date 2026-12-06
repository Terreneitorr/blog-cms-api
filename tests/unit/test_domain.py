from datetime import UTC, datetime

import pytest

from app.domain.errors import DatoInvalido
from app.domain.post import CambiosPost, NuevoPost, Post, normalizar_tags

T0 = datetime(2026, 1, 1, tzinfo=UTC)
T1 = datetime(2026, 2, 1, tzinfo=UTC)


def nuevo(**kw):
    base = dict(slug="hola-mundo", title="Hola", excerpt="Resumen", content="Texto")
    return NuevoPost(**{**base, **kw})


def test_tags_se_normalizan_sin_duplicados_ni_vacias():
    assert normalizar_tags(["API", " backend ", "api", "  "]) == ["api", "backend"]


@pytest.mark.parametrize("slug", ["Hola", "hola mundo", "-hola", "hola-", "hola--mundo", "", "ñandú"])
def test_slug_que_no_es_kebab_case_se_rechaza(slug):
    with pytest.raises(DatoInvalido):
        nuevo(slug=slug)


@pytest.mark.parametrize(
    "campo,valor",
    [
        ("title", ""),
        ("title", "x" * 121),
        ("excerpt", ""),
        ("excerpt", "x" * 201),
        ("content", ""),
        ("image", "x" * 301),
        ("reading_time", "x" * 31),
    ],
)
def test_limites_de_longitud(campo, valor):
    with pytest.raises(DatoInvalido):
        nuevo(**{campo: valor})


def test_crear_fija_las_tres_fechas_y_deja_id_vacio():
    p = Post.crear(nuevo(), T0)
    assert p.date == p.created_at == p.updated_at == T0
    assert p.id is None and p.published is True


def test_editar_cambia_solo_lo_editable_y_actualiza_updated_at():
    p = Post.crear(nuevo(tags=["a"]), T0)
    p.id = 7
    p.editar(CambiosPost(title="Nuevo", excerpt="E", content="C", tags=["B"], published=False), T1)
    assert (p.title, p.tags, p.published) == ("Nuevo", ["b"], False)
    assert p.slug == "hola-mundo" and p.id == 7  # inmutables
    assert p.created_at == p.date == T0 and p.updated_at == T1

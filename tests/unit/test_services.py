from datetime import UTC, datetime, timedelta

import pytest

from app.application.services import AuthService, PostService
from app.domain.errors import CredencialesInvalidas, PostNoEncontrado, SesionInvalida, SlugDuplicado
from app.domain.post import CambiosPost, NuevoPost
from app.infrastructure.session_tokens import HmacSesiones
from tests.unit.fakes import FakePostRepository


class RelojFalso:
    def __init__(self):
        self.t = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self):
        self.t += timedelta(minutes=1)
        return self.t


@pytest.fixture
def servicio():
    return PostService(FakePostRepository(), ahora=RelojFalso())


def nuevo(slug="uno", **kw):
    return NuevoPost(slug=slug, title="T", excerpt="E", content="C", **kw)


def test_crear_asigna_id_y_se_puede_obtener(servicio):
    creado = servicio.crear(nuevo())
    assert creado.id == 1
    assert servicio.obtener("uno").title == "T"


def test_slug_duplicado(servicio):
    servicio.crear(nuevo())
    with pytest.raises(SlugDuplicado):
        servicio.crear(nuevo())


def test_obtener_inexistente(servicio):
    with pytest.raises(PostNoEncontrado):
        servicio.obtener("nada")


def test_editar_actualiza_y_conserva_slug_y_fecha(servicio):
    original = servicio.crear(nuevo())
    servicio.editar("uno", CambiosPost(title="Otro", excerpt="E", content="C"))
    editado = servicio.obtener("uno")
    assert editado.title == "Otro" and editado.slug == "uno"
    assert editado.date == original.date
    assert editado.updated_at > original.updated_at


def test_editar_inexistente(servicio):
    with pytest.raises(PostNoEncontrado):
        servicio.editar("nada", CambiosPost(title="x", excerpt="x", content="x"))


def test_obtener_publicado_oculta_los_borradores(servicio):
    servicio.crear(nuevo("borrador", published=False))
    servicio.crear(nuevo("publico"))
    assert servicio.obtener_publicado("publico").slug == "publico"
    with pytest.raises(PostNoEncontrado):
        servicio.obtener_publicado("borrador")


def test_eliminar_y_eliminar_de_nuevo(servicio):
    servicio.crear(nuevo())
    servicio.eliminar("uno")
    with pytest.raises(PostNoEncontrado):
        servicio.eliminar("uno")


def test_listar_filtra_y_ordena_mas_reciente_primero(servicio):
    servicio.crear(nuevo("a", tags=["x"]))
    servicio.crear(nuevo("b", published=False, tags=["x", "y"]))
    servicio.crear(nuevo("c", tags=["y"]))
    assert [p.slug for p in servicio.listar()] == ["c", "b", "a"]
    assert [p.slug for p in servicio.listar(publicado=False)] == ["b"]
    assert [p.slug for p in servicio.listar(tag=" X ")] == ["b", "a"]


# ---------- Sesión ----------
@pytest.fixture
def auth():
    return AuthService(HmacSesiones("secreto-de-prueba-largo", 8), "clave-correcta-1")


def test_login_correcto_emite_token_vigente(auth):
    token = auth.iniciar_sesion("clave-correcta-1")
    auth.exigir_sesion(token)  # no lanza


def test_login_incorrecto(auth):
    with pytest.raises(CredencialesInvalidas):
        auth.iniciar_sesion("mala")


@pytest.mark.parametrize("token", [None, "", "basura", "9999999999.firma-falsa"])
def test_token_invalido(auth, token):
    with pytest.raises(SesionInvalida):
        auth.exigir_sesion(token)

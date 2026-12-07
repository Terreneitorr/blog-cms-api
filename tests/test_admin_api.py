import time

import pytest

from app.api.dependencies import COOKIE_NAME
from app.infrastructure.config import get_settings
from app.infrastructure.session_tokens import _firmar
from tests.conftest import PASSWORD, POST_EJEMPLO

BASE = "/api/v1/admin"


def crear(c, **cambios):
    return c.post(f"{BASE}/posts", json={**POST_EJEMPLO, **cambios})


# ---------- Sesión ----------
def test_login_correcto_entrega_cookie_segura(client):
    r = client.post(f"{BASE}/login", json={"password": PASSWORD})
    assert r.status_code == 200
    assert r.json() == {"ok": True}
    cookie = r.headers["set-cookie"]
    assert COOKIE_NAME in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie


def test_login_password_incorrecta_401(client):
    r = client.post(f"{BASE}/login", json={"password": "incorrecta"})
    assert r.status_code == 401
    assert r.json() == {"error": "Contraseña incorrecta.", "status": 401}
    assert "set-cookie" not in r.headers


@pytest.mark.parametrize("cuerpo", [{}, {"otra": "cosa"}, {"password": ""}])
def test_login_body_invalido_400(client, cuerpo):
    assert client.post(f"{BASE}/login", json=cuerpo).status_code == 400


def test_login_json_malformado_400(client):
    r = client.post(f"{BASE}/login", content="{no es json", headers={"Content-Type": "application/json"})
    assert r.status_code == 400
    assert "JSON" in r.json()["error"]


def test_logout_cierra_la_sesion(admin):
    assert admin.get(f"{BASE}/posts").status_code == 200
    assert admin.post(f"{BASE}/logout").json() == {"ok": True}
    assert admin.get(f"{BASE}/posts").status_code == 401


def test_logout_no_exige_sesion(client):
    assert client.post(f"{BASE}/logout").status_code == 200


# ---------- Protección: sin sesión válida, 401 en todo ----------
@pytest.mark.parametrize(
    "metodo,ruta,cuerpo",
    [
        ("GET", "/posts", None),
        ("POST", "/posts", {}),  # 401 antes que el 400 por body vacío
        ("GET", "/posts/x", None),
        ("PUT", "/posts/x", {}),
        ("DELETE", "/posts/x", None),
    ],
)
def test_rutas_de_posts_exigen_sesion(client, metodo, ruta, cuerpo):
    r = client.request(metodo, BASE + ruta, json=cuerpo)
    assert r.status_code == 401
    assert r.json() == {"error": "No autorizado.", "status": 401}


def test_cookie_manipulada_o_vencida_es_rechazada(client):
    s = get_settings()
    vencida = str(int(time.time()) - 10)
    for token in ["basura", "123.abc", f"{vencida}.{_firmar(vencida, s.session_secret)}"]:
        client.cookies.set(COOKIE_NAME, token)
        assert client.get(f"{BASE}/posts").status_code == 401, token


# ---------- Crear ----------
def test_crear_post_201_con_location(admin):
    r = crear(admin)
    assert r.status_code == 201
    assert r.json() == {"ok": True, "slug": "mi-primer-post"}
    assert r.headers["location"] == f"{BASE}/posts/mi-primer-post"


def test_crear_normaliza_tags(admin):
    crear(admin)
    assert admin.get(f"{BASE}/posts/mi-primer-post").json()["tags"] == ["api", "backend"]


def test_crear_slug_duplicado_400(admin):
    assert crear(admin).status_code == 201
    r = crear(admin)
    assert r.status_code == 400
    assert "slug" in r.json()["error"]


@pytest.mark.parametrize("campo", ["slug", "title", "excerpt", "content"])
def test_crear_campos_requeridos_400(admin, campo):
    cuerpo = {k: v for k, v in POST_EJEMPLO.items() if k != campo}
    r = admin.post(f"{BASE}/posts", json=cuerpo)
    assert r.status_code == 400
    assert campo in r.json()["error"]


@pytest.mark.parametrize("slug", ["Con Mayusculas", "con_guion_bajo", "-empieza", "termina-", "dos--guiones"])
def test_crear_slug_debe_ser_kebab_case(admin, slug):
    assert crear(admin, slug=slug).status_code == 400


@pytest.mark.parametrize("campo", ["id", "date", "created_at", "updated_at", "otro"])
def test_crear_rechaza_campos_de_solo_lectura(admin, campo):
    r = crear(admin, **{campo: "x"})
    assert r.status_code == 400
    assert campo in r.json()["error"]


# ---------- Leer ----------
def test_listar_incluye_borradores_y_oculta_content(admin):
    crear(admin, slug="publicado")
    crear(admin, slug="borrador", published=False)
    r = admin.get(f"{BASE}/posts")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["total"] == 2
    assert {p["slug"] for p in cuerpo["data"]} == {"publicado", "borrador"}
    assert all("content" not in p for p in cuerpo["data"])  # filtrado por response_model


def test_listar_filtros_published_y_tag(admin):
    crear(admin, slug="a", tags=["api"])
    crear(admin, slug="b", tags=["diseño"], published=False)

    def get(q):
        return {p["slug"] for p in admin.get(f"{BASE}/posts{q}").json()["data"]}

    assert get("?published=false") == {"b"}
    assert get("?published=true") == {"a"}
    assert get("?tag=API") == {"a"}
    assert get("?tag=diseño&published=false") == {"b"}
    assert get("?tag=nada") == set()


def test_ver_post_incluye_content_y_campos_del_sistema(admin):
    crear(admin)
    r = admin.get(f"{BASE}/posts/mi-primer-post")
    assert r.status_code == 200
    p = r.json()
    assert p["content"].startswith("Primer párrafo")
    assert p["readingTime"] == "3 min"
    assert p["published"] is True
    assert p["id"] >= 1 and p["date"] and p["created_at"] and p["updated_at"]


def test_ver_post_inexistente_404(admin):
    r = admin.get(f"{BASE}/posts/no-existe")
    assert r.status_code == 404
    assert r.json() == {"error": "No existe ese post.", "status": 404}


# ---------- Editar ----------
def test_editar_post(admin):
    crear(admin)
    nuevo = {"title": "Título nuevo", "excerpt": "e", "content": "c", "published": False}
    r = admin.put(f"{BASE}/posts/mi-primer-post", json=nuevo)
    assert r.status_code == 200 and r.json() == {"ok": True}
    p = admin.get(f"{BASE}/posts/mi-primer-post").json()
    assert p["title"] == "Título nuevo" and p["published"] is False
    assert p["slug"] == "mi-primer-post"  # inmutable


def test_editar_no_permite_cambiar_slug(admin):
    crear(admin)
    cuerpo = {"slug": "otro", "title": "t", "excerpt": "e", "content": "c"}
    assert admin.put(f"{BASE}/posts/mi-primer-post", json=cuerpo).status_code == 400


def test_editar_inexistente_404(admin):
    cuerpo = {"title": "t", "excerpt": "e", "content": "c"}
    assert admin.put(f"{BASE}/posts/no-existe", json=cuerpo).status_code == 404


def test_editar_body_incompleto_400(admin):
    crear(admin)
    assert admin.put(f"{BASE}/posts/mi-primer-post", json={"title": "solo título"}).status_code == 400


# ---------- Eliminar ----------
def test_eliminar_post(admin):
    crear(admin)
    r = admin.delete(f"{BASE}/posts/mi-primer-post")
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert admin.get(f"{BASE}/posts/mi-primer-post").status_code == 404
    assert admin.delete(f"{BASE}/posts/mi-primer-post").status_code == 404


# ---------- Transversales ----------
def test_cabecera_de_version_en_exitos_y_errores(admin, client):
    assert admin.get(f"{BASE}/posts").headers["x-api-version"] == "1"
    assert admin.get(f"{BASE}/posts/no-existe").headers["x-api-version"] == "1"
    assert admin.get("/ruta-que-no-existe").headers["x-api-version"] == "1"


def test_metodo_no_permitido_405_con_allow(client):
    r = client.get(f"{BASE}/login")
    assert r.status_code == 405
    assert r.json()["status"] == 405
    assert "POST" in r.headers["allow"]


def test_openapi_documenta_todos_los_endpoints_y_codigos(client):
    spec = client.get("/openapi.json").json()
    rutas = spec["paths"]
    assert set(rutas) == {
        "/health",
        "/api/v1/posts",
        "/api/v1/posts/{slug}",
        f"{BASE}/login",
        f"{BASE}/logout",
        f"{BASE}/posts",
        f"{BASE}/posts/{{slug}}",
    }
    assert {"201", "400", "401"} <= set(rutas[f"{BASE}/posts"]["post"]["responses"])
    assert {"200", "401", "404"} <= set(rutas[f"{BASE}/posts/{{slug}}"]["delete"]["responses"])


def test_fechas_siempre_con_zona_utc(admin):
    crear(admin)
    p = admin.get(f"{BASE}/posts/mi-primer-post").json()
    assert all(p[k].endswith(("Z", "+00:00")) for k in ("date", "created_at", "updated_at"))


def test_openapi_no_anuncia_422_porque_la_api_responde_400(client):
    spec = client.get("/openapi.json").json()
    for ruta in spec["paths"].values():
        for operacion in ruta.values():
            assert "422" not in operacion["responses"]
    assert "HTTPValidationError" not in spec["components"]["schemas"]


def test_valor_invalido_en_query_responde_400(admin):
    assert admin.get(f"{BASE}/posts?published=quizas").status_code == 400


# ---------- Operación ----------
def test_health_responde_sin_sesion_y_con_version(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
    assert r.headers["X-API-Version"] == "1"


# ---------- Lectura pública ----------
def test_publico_lista_solo_publicados_sin_sesion_y_sin_content(admin):
    crear(admin, slug="visible")
    crear(admin, slug="oculto", published=False)
    admin.post(f"{BASE}/logout")
    r = admin.get("/api/v1/posts")
    assert r.status_code == 200
    assert [p["slug"] for p in r.json()["data"]] == ["visible"]
    assert "content" not in r.json()["data"][0]


def test_publico_detalle_de_publicado_y_borrador_404(admin):
    crear(admin, slug="visible")
    crear(admin, slug="oculto", published=False)
    admin.post(f"{BASE}/logout")
    ok = admin.get("/api/v1/posts/visible")
    assert ok.status_code == 200 and ok.json()["content"]
    assert admin.get("/api/v1/posts/oculto").status_code == 404
    assert admin.get("/api/v1/posts/nada").status_code == 404


def test_publico_no_permite_escribir(client):
    assert client.post("/api/v1/posts", json={}).status_code == 405
    assert client.delete("/api/v1/posts/x").status_code == 405

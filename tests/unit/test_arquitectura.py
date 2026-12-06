"""Regla de dependencia: los imports solo pueden apuntar hacia adentro.

    api  →  application  →  domain  ←  infrastructure
(infrastructure implementa los puertos de application; `api/dependencies.py` es la
raíz de composición y por eso es el único módulo de `api` que conoce infraestructura.)
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2] / "app"

# capa -> capas de `app` que NO puede importar
PROHIBIDO = {
    "domain": {"application", "infrastructure", "api"},
    "application": {"infrastructure", "api"},
    "infrastructure": {"api"},
}
EXTERNAS_PROHIBIDAS_EN_DOMINIO = {"fastapi", "sqlalchemy", "pydantic", "starlette"}
EXTERNAS_PROHIBIDAS_EN_APLICACION = {"fastapi", "sqlalchemy", "starlette"}
# Excepción documentada: la API toma settings de infraestructura en login y en la composición.
PERMITIDOS_EN_API = {"dependencies.py", "auth.py"}


def _imports(archivo: Path) -> set[str]:
    nombres = set()
    for nodo in ast.walk(ast.parse(archivo.read_text())):
        if isinstance(nodo, ast.Import):
            nombres |= {a.name for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nombres.add(nodo.module)
    return nombres


def _archivos(capa: str):
    return sorted((RAIZ / capa).rglob("*.py"))


def test_las_capas_no_importan_hacia_afuera():
    fallos = []
    for capa, vetadas in PROHIBIDO.items():
        for archivo in _archivos(capa):
            for mod in _imports(archivo):
                partes = mod.split(".")
                if partes[0] == "app" and len(partes) > 1 and partes[1] in vetadas:
                    fallos.append(f"{archivo.relative_to(RAIZ)} importa {mod}")
    assert not fallos, "\n".join(fallos)


def test_dominio_y_aplicacion_no_dependen_de_frameworks():
    fallos = []
    capas = (
        ("domain", EXTERNAS_PROHIBIDAS_EN_DOMINIO),
        ("application", EXTERNAS_PROHIBIDAS_EN_APLICACION),
    )
    for capa, vetadas in capas:
        for archivo in _archivos(capa):
            for mod in _imports(archivo):
                if mod.split(".")[0] in vetadas:
                    fallos.append(f"{archivo.relative_to(RAIZ)} importa {mod}")
    assert not fallos, "\n".join(fallos)


def test_solo_la_composicion_de_la_api_conoce_infraestructura():
    fallos = []
    for archivo in _archivos("api"):
        if archivo.name in PERMITIDOS_EN_API:
            continue
        for mod in _imports(archivo):
            if mod.startswith("app.infrastructure"):
                fallos.append(f"{archivo.relative_to(RAIZ)} importa {mod}")
    assert not fallos, "\n".join(fallos)

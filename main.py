from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from app.api.errors import registrar_errores
from app.api.routers import auth, posts, public
from app.infrastructure.config import get_settings
from app.infrastructure.db import create_tables

API_VERSION = "1"

DESCRIPCION = """
Servicio de **administración del blog** (CMS). No entrega contenido a los visitantes:
eso lo hace la API pública de lectura. Aquí solo el administrador crea, edita,
publica y elimina entradas.

1. `POST /api/v1/admin/login` con la contraseña → el navegador guarda la cookie `cms_session`.
2. Con la cookie, el resto de las rutas de `/api/v1/admin/posts` quedan habilitadas.
"""


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_tables()  # crea la tabla `posts` si todavía no existe
    yield


app = FastAPI(
    title="Blog CMS — API de administración",
    version=f"{API_VERSION}.0.0",
    description=DESCRIPCION,
    lifespan=lifespan,
)


@app.middleware("http")
async def cabecera_de_version(request: Request, call_next):
    """Agrega X-API-Version a toda respuesta, incluidos los errores."""
    respuesta = await call_next(request)
    respuesta.headers["X-API-Version"] = API_VERSION
    return respuesta


registrar_errores(app)

if origenes := get_settings().cors_origins_lista:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origenes,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )


def _openapi_sin_422():
    """FastAPI anuncia 422 en la documentación; aquí los datos inválidos devuelven 400.

    Se quita el 422 (y sus esquemas) para que /docs documente solo lo que la API
    realmente responde.
    """
    if app.openapi_schema:
        return app.openapi_schema
    esquema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    for ruta in esquema["paths"].values():
        for operacion in ruta.values():
            operacion["responses"].pop("422", None)
    for nombre in ("HTTPValidationError", "ValidationError"):
        esquema.get("components", {}).get("schemas", {}).pop(nombre, None)
    app.openapi_schema = esquema
    return esquema


app.openapi = _openapi_sin_422

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(public.router)


@app.get("/health", tags=["Operación"], summary="Healthcheck", include_in_schema=True)
def health() -> dict:
    """Para que la plataforma verifique que la nueva versión está viva antes de darle tráfico."""
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def raiz():
    return {"servicio": "blog-admin-api", "version": API_VERSION, "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", reload=True)

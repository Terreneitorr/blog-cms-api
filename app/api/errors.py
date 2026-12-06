"""Traducción de errores al formato del contrato: siempre {"error": "...", "status": N}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.errors import (
    CredencialesInvalidas,
    DatoInvalido,
    ErrorDeDominio,
    PostNoEncontrado,
    SesionInvalida,
    SlugDuplicado,
)

# Aquí —y solo aquí— se decide qué código HTTP corresponde a cada error de negocio.
CODIGO_HTTP: dict[type[ErrorDeDominio], int] = {
    PostNoEncontrado: 404,
    SlugDuplicado: 400,
    DatoInvalido: 400,
    CredencialesInvalidas: 401,
    SesionInvalida: 401,
}


def _respuesta(status: int, mensaje: str, headers: dict | None = None) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": mensaje, "status": status}, headers=headers)


def _describir(error: dict) -> str:
    campo = ".".join(str(p) for p in error["loc"][1:]) or "body"
    tipo = error["type"]
    if tipo == "json_invalid":
        return "El body no es un JSON válido."
    if tipo == "missing":
        return f"'{campo}' es requerido."
    if tipo == "extra_forbidden":
        return f"'{campo}' no se puede enviar (campo desconocido, de solo lectura o inmutable)."
    mensaje = error["msg"].removeprefix("Value error, ")
    return f"'{campo}': {mensaje}"


def registrar_errores(app: FastAPI) -> None:
    @app.exception_handler(ErrorDeDominio)
    async def error_de_dominio(_: Request, exc: ErrorDeDominio):
        return _respuesta(CODIGO_HTTP.get(type(exc), 400), str(exc))

    @app.exception_handler(StarletteHTTPException)
    async def error_http(_: Request, exc: StarletteHTTPException):
        return _respuesta(exc.status_code, str(exc.detail), getattr(exc, "headers", None))

    @app.exception_handler(RequestValidationError)
    async def error_de_validacion(_: Request, exc: RequestValidationError):
        """El contrato define 400 (no el 422 por defecto de FastAPI) para datos inválidos."""
        return _respuesta(400, " ".join(_describir(e) for e in exc.errors()))

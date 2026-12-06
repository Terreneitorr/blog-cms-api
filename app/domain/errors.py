"""Errores de negocio. No saben nada de HTTP: la capa `api` decide qué código les toca."""


class ErrorDeDominio(Exception):
    """Base de todos los errores de negocio; `str(e)` es el mensaje para el usuario."""


class PostNoEncontrado(ErrorDeDominio):
    def __init__(self, slug: str):
        super().__init__("No existe ese post.")
        self.slug = slug


class SlugDuplicado(ErrorDeDominio):
    def __init__(self, slug: str):
        super().__init__(f"Ya existe un post con el slug '{slug}'.")
        self.slug = slug


class DatoInvalido(ErrorDeDominio):
    """Se intentó construir un post que rompe una invariante del Bloque 3."""


class CredencialesInvalidas(ErrorDeDominio):
    def __init__(self):
        super().__init__("Contraseña incorrecta.")


class SesionInvalida(ErrorDeDominio):
    def __init__(self):
        super().__init__("No autorizado.")

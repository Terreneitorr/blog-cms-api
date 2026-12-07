from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración leída de variables de entorno (o del archivo .env).

    No hay valores por defecto para los secretos: si faltan, la aplicación
    no arranca. Así nunca queda un CMS abierto por olvido.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    admin_password: str = Field(min_length=8)
    session_secret: str = Field(min_length=16)
    # SQLite para desarrollo local; en producción, la URL de Postgres.
    database_url: str = "sqlite:///./blog.db"
    # En local (http://localhost) pon COOKIE_SECURE=false para que las
    # herramientas de prueba reciban la cookie.
    cookie_secure: bool = True
    session_hours: int = 8
    # Orígenes del frontend autorizados por CORS, separados por coma. Vacío = sin CORS
    # (lo correcto si el frontend llama a /api por el mismo dominio, vía rewrite).
    cors_origins: str = ""

    @property
    def cors_origins_lista(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        """Normaliza la URL que entregan Vercel/Neon al formato de SQLAlchemy + psycopg 3."""
        url = self.database_url
        for prefijo in ("postgres://", "postgresql://"):
            if url.startswith(prefijo):
                return "postgresql+psycopg://" + url[len(prefijo) :]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()

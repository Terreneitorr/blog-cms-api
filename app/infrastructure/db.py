import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.infrastructure.config import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    url = get_settings().sqlalchemy_url
    opciones: dict = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        # FastAPI atiende peticiones desde distintos hilos.
        opciones["connect_args"] = {"check_same_thread": False}
    elif os.getenv("VERCEL"):
        # En funciones serverless no conviene mantener un pool de conexiones.
        opciones["poolclass"] = NullPool
    return create_engine(url, **opciones)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Dependencia: una sesión de BD por petición, siempre cerrada al terminar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables() -> None:
    from app.infrastructure import orm  # noqa: F401  (registra la tabla en Base)

    Base.metadata.create_all(engine)

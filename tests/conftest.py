import os
import tempfile

# Las variables de entorno deben existir ANTES de importar la aplicación.
os.environ.update(
    ADMIN_PASSWORD="clave-de-prueba-123",
    SESSION_SECRET="secreto-de-prueba-largo-123456",
    COOKIE_SECURE="false",
    DATABASE_URL=f"sqlite:///{tempfile.mkdtemp()}/test.db",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.infrastructure.db import Base, engine  # noqa: E402
from main import app  # noqa: E402

PASSWORD = os.environ["ADMIN_PASSWORD"]

POST_EJEMPLO = {
    "slug": "mi-primer-post",
    "title": "Mi primer post",
    "excerpt": "Resumen corto",
    "content": "Primer párrafo.\n\nSegundo párrafo.",
    "tags": ["API", " backend ", "api"],
    "readingTime": "3 min",
}


@pytest.fixture
def client():
    """Cliente sin sesión, con la base de datos limpia en cada prueba."""
    Base.metadata.drop_all(engine)
    with TestClient(app) as c:  # entrar al `with` ejecuta el lifespan (crea tablas)
        yield c


@pytest.fixture
def admin(client):
    """Cliente con la sesión del administrador ya iniciada."""
    r = client.post("/api/v1/admin/login", json={"password": PASSWORD})
    assert r.status_code == 200
    return client

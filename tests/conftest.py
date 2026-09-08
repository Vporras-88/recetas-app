import pytest
from fastapi.testclient import TestClient

from recetas_app.database.connection import create_in_memory_connection
from recetas_app.web.app import app
from recetas_app.web.dependencies import get_db


@pytest.fixture
def connection():
    conn = create_in_memory_connection()
    yield conn
    conn.close()


@pytest.fixture
def client(connection):
    """TestClient de la app web, con la BD en memoria inyectada por dependency override.

    Se instancia sin usar `with TestClient(app) as ...` a propósito: eso
    dispararía el evento startup de la app, que abre y siembra la base de
    datos REAL del proyecto (recetas.db) — algo que no queremos que hagan
    los tests.
    """
    app.dependency_overrides[get_db] = lambda: connection
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()

import pytest

from recetas_app.database.connection import create_in_memory_connection


@pytest.fixture
def connection():
    conn = create_in_memory_connection()
    yield conn
    conn.close()

"""Dependencias de FastAPI: una conexión SQLite por request."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator

from recetas_app.database.connection import create_connection


def get_db() -> Iterator[sqlite3.Connection]:
    connection = create_connection()
    try:
        yield connection
    finally:
        connection.close()

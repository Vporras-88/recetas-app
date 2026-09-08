"""Gestión de la conexión a la base de datos SQLite.

Este módulo es la única parte de la aplicación que sabe *dónde* vive la
base de datos y cómo abrirla. Los repositorios (en `models/`) reciben una
conexión ya abierta y solo se preocupan de ejecutar SQL sobre ella.
"""

from __future__ import annotations

import sqlite3
import threading
from importlib import resources
from pathlib import Path

DB_FILENAME = "recetas.db"

# Rutas de BD (resueltas) para las que ya se aplicó el esquema/migración en
# este proceso. `get_db()` abre una conexión nueva por cada request web, y
# sin este caché cada una repetiría el `executescript` del esquema completo
# y la migración de columnas, que solo hacen falta la primera vez que se
# abre el archivo.
_esquemas_aplicados: set[Path] = set()
_lock_esquemas_aplicados = threading.Lock()


def get_db_path() -> Path:
    """Devuelve la ruta al archivo de base de datos, en la raíz del proyecto."""
    # Sube desde src/recetas_app/database/ hasta la raíz del proyecto.
    project_root = Path(__file__).resolve().parents[3]
    return project_root / DB_FILENAME


def create_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Abre (y si hace falta crea) la base de datos y aplica el esquema."""
    path = Path(db_path) if db_path is not None else get_db_path()
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    _apply_schema_una_vez(connection, path)
    return connection


def create_in_memory_connection() -> sqlite3.Connection:
    """Crea una conexión SQLite en memoria (usada en tests).

    `check_same_thread=False` porque los tests de la interfaz web la
    comparten entre el hilo del test (fixtures) y el hilo en el que
    `TestClient`/Starlette ejecuta las rutas síncronas.
    """
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    _apply_schema(connection)
    return connection


def _apply_schema_una_vez(connection: sqlite3.Connection, path: Path) -> None:
    """Aplica el esquema y las migraciones, salvo que ya se hayan aplicado
    a esta misma base de datos antes en este proceso (ver `_esquemas_aplicados`).
    """
    path_resuelta = path.resolve()
    with _lock_esquemas_aplicados:
        if path_resuelta in _esquemas_aplicados:
            return
        _apply_schema(connection)
        _esquemas_aplicados.add(path_resuelta)


def _apply_schema(connection: sqlite3.Connection) -> None:
    schema_sql = resources.files("recetas_app.database").joinpath("schema.sql").read_text(
        encoding="utf-8"
    )
    connection.executescript(schema_sql)
    connection.commit()
    _migrar_columnas_nuevas(connection)


def _migrar_columnas_nuevas(connection: sqlite3.Connection) -> None:
    """Añade columnas nuevas a bases de datos creadas con un esquema anterior.

    `CREATE TABLE IF NOT EXISTS` no modifica tablas ya existentes, así que
    una base de datos antigua (p. ej. un `recetas.db` generado antes de
    añadir la foto) necesita este ALTER TABLE para ponerse al día. Los
    `CHECK` se repiten aquí igual que en `schema.sql` para que una base de
    datos migrada acabe con las mismas garantías de integridad que una nueva.
    """
    columnas = {fila["name"] for fila in connection.execute("PRAGMA table_info(receta)")}
    if "foto" not in columnas:
        connection.execute("ALTER TABLE receta ADD COLUMN foto TEXT")
        connection.commit()
    if "tipo_comida" not in columnas:
        connection.execute(
            "ALTER TABLE receta ADD COLUMN tipo_comida TEXT "
            "CHECK (tipo_comida IN ('desayuno', 'almuerzo', 'cena'))"
        )
        connection.commit()

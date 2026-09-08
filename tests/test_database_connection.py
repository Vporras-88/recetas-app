"""Tests de gestión de conexión/esquema de la base de datos (database/connection.py)."""

import sqlite3

import pytest

from recetas_app.database import connection as connection_module
from recetas_app.database.connection import create_connection


@pytest.fixture(autouse=True)
def _limpiar_cache_esquemas():
    """El caché de rutas con esquema aplicado es un estado global del proceso
    (ver `_apply_schema_una_vez`); se limpia entre tests para que no dependan
    del orden de ejecución.
    """
    connection_module._esquemas_aplicados.clear()
    yield
    connection_module._esquemas_aplicados.clear()


def _crear_bd_con_esquema_antiguo(path):
    """Crea una BD con la tabla `receta` tal como era antes de añadir
    `foto`/`tipo_comida`, para poder probar la migración sobre ella.
    """
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE receta (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre                  TEXT NOT NULL,
            descripcion             TEXT,
            categoria_id            INTEGER,
            tiempo_preparacion_min  INTEGER,
            porciones               INTEGER,
            dificultad              TEXT CHECK (dificultad IN ('fácil', 'media', 'difícil')),
            favorita                INTEGER NOT NULL DEFAULT 0 CHECK (favorita IN (0, 1)),
            fecha_creacion          TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


class TestMigracionColumnasNuevas:
    def test_anade_columnas_foto_y_tipo_comida(self, tmp_path):
        db_path = tmp_path / "vieja.db"
        _crear_bd_con_esquema_antiguo(db_path)

        conn = create_connection(db_path)
        columnas = {fila["name"] for fila in conn.execute("PRAGMA table_info(receta)")}

        assert {"foto", "tipo_comida"} <= columnas

    def test_tipo_comida_migrado_respeta_el_check_constraint(self, tmp_path):
        db_path = tmp_path / "vieja.db"
        _crear_bd_con_esquema_antiguo(db_path)

        conn = create_connection(db_path)
        conn.execute(
            "INSERT INTO receta (nombre, dificultad, fecha_creacion) VALUES (?, ?, ?)",
            ("Tortilla", "fácil", "2024-01-01"),
        )
        conn.commit()
        receta_id = conn.execute(
            "SELECT id FROM receta WHERE nombre = 'Tortilla'"
        ).fetchone()["id"]

        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "UPDATE receta SET tipo_comida = ? WHERE id = ?",
                ("no-es-un-tipo-valido", receta_id),
            )

    def test_tipo_comida_migrado_acepta_un_valor_valido(self, tmp_path):
        db_path = tmp_path / "vieja.db"
        _crear_bd_con_esquema_antiguo(db_path)

        conn = create_connection(db_path)
        conn.execute(
            "INSERT INTO receta (nombre, dificultad, tipo_comida, fecha_creacion) "
            "VALUES (?, ?, ?, ?)",
            ("Tortilla", "fácil", "desayuno", "2024-01-01"),
        )
        conn.commit()

        valor = conn.execute("SELECT tipo_comida FROM receta").fetchone()["tipo_comida"]
        assert valor == "desayuno"


class TestEsquemaSeAplicaUnaSolaVezPorArchivo:
    def test_segunda_conexion_al_mismo_archivo_no_reaplica_el_esquema(self, tmp_path, monkeypatch):
        db_path = tmp_path / "recetas.db"
        llamadas = []
        original = connection_module._apply_schema

        def _apply_schema_espia(conn):
            llamadas.append(1)
            original(conn)

        monkeypatch.setattr(connection_module, "_apply_schema", _apply_schema_espia)

        create_connection(db_path).close()
        create_connection(db_path).close()
        create_connection(db_path).close()

        assert len(llamadas) == 1

    def test_archivos_distintos_si_aplican_el_esquema_cada_uno(self, tmp_path, monkeypatch):
        llamadas = []
        original = connection_module._apply_schema

        def _apply_schema_espia(conn):
            llamadas.append(1)
            original(conn)

        monkeypatch.setattr(connection_module, "_apply_schema", _apply_schema_espia)

        create_connection(tmp_path / "uno.db").close()
        create_connection(tmp_path / "dos.db").close()

        assert len(llamadas) == 2

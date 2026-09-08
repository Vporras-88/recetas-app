"""Modelo y repositorio de Categoria.

El repositorio es la única parte del código que ejecuta SQL. No imprime
nada ni pide input: solo recibe datos y devuelve datos/objetos.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Categoria:
    id: int | None
    nombre: str

    @staticmethod
    def from_row(row: sqlite3.Row) -> "Categoria":
        return Categoria(id=row["id"], nombre=row["nombre"])


class CategoriaRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    def crear(self, nombre: str) -> Categoria:
        cursor = self._conn.execute(
            "INSERT INTO categoria (nombre) VALUES (?)", (nombre,)
        )
        self._conn.commit()
        return Categoria(id=cursor.lastrowid, nombre=nombre)

    def listar(self) -> list[Categoria]:
        rows = self._conn.execute(
            "SELECT id, nombre FROM categoria ORDER BY nombre"
        ).fetchall()
        return [Categoria.from_row(row) for row in rows]

    def obtener_por_id(self, categoria_id: int) -> Categoria | None:
        row = self._conn.execute(
            "SELECT id, nombre FROM categoria WHERE id = ?", (categoria_id,)
        ).fetchone()
        return Categoria.from_row(row) if row else None

    def obtener_por_nombre(self, nombre: str) -> Categoria | None:
        row = self._conn.execute(
            "SELECT id, nombre FROM categoria WHERE nombre = ?", (nombre,)
        ).fetchone()
        return Categoria.from_row(row) if row else None

    def existe_nombre(self, nombre: str) -> bool:
        return self.obtener_por_nombre(nombre) is not None

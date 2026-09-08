"""Modelo y repositorio de Ingrediente, y de la relación Receta-Ingrediente."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass
class Ingrediente:
    id: int | None
    nombre: str

    @staticmethod
    def from_row(row: sqlite3.Row) -> "Ingrediente":
        return Ingrediente(id=row["id"], nombre=row["nombre"])


@dataclass
class IngredienteReceta:
    """Un ingrediente ya asociado a una receta, con cantidad y unidad."""

    ingrediente: Ingrediente
    cantidad: float | None
    unidad: str | None


class IngredienteRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    def obtener_o_crear(self, nombre: str) -> Ingrediente:
        """Devuelve el ingrediente existente por nombre, o lo crea si no existe.

        Esto mantiene el catálogo de ingredientes sin duplicados: "cebolla"
        se guarda una sola vez aunque aparezca en varias recetas.
        """
        nombre_normalizado = nombre.strip().lower()
        row = self._conn.execute(
            "SELECT id, nombre FROM ingrediente WHERE nombre = ?",
            (nombre_normalizado,),
        ).fetchone()
        if row:
            return Ingrediente.from_row(row)

        cursor = self._conn.execute(
            "INSERT INTO ingrediente (nombre) VALUES (?)", (nombre_normalizado,)
        )
        self._conn.commit()
        return Ingrediente(id=cursor.lastrowid, nombre=nombre_normalizado)

    def listar(self) -> list[Ingrediente]:
        rows = self._conn.execute(
            "SELECT id, nombre FROM ingrediente ORDER BY nombre"
        ).fetchall()
        return [Ingrediente.from_row(row) for row in rows]


class RecetaIngredienteRepository:
    """Gestiona la tabla intermedia receta_ingrediente."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection

    def reemplazar_ingredientes(
        self, receta_id: int, ingredientes: list[IngredienteReceta]
    ) -> None:
        """Borra los ingredientes actuales de la receta y guarda los nuevos.

        Se usa tanto al crear como al editar una receta: es más simple y
        seguro que calcular un diff entre la lista vieja y la nueva.
        """
        self._conn.execute(
            "DELETE FROM receta_ingrediente WHERE receta_id = ?", (receta_id,)
        )
        for item in ingredientes:
            self._conn.execute(
                """
                INSERT INTO receta_ingrediente
                    (receta_id, ingrediente_id, cantidad, unidad)
                VALUES (?, ?, ?, ?)
                """,
                (receta_id, item.ingrediente.id, item.cantidad, item.unidad),
            )
        self._conn.commit()

    def listar_por_receta(self, receta_id: int) -> list[IngredienteReceta]:
        rows = self._conn.execute(
            """
            SELECT i.id AS ingrediente_id, i.nombre AS ingrediente_nombre,
                   ri.cantidad, ri.unidad
            FROM receta_ingrediente ri
            JOIN ingrediente i ON i.id = ri.ingrediente_id
            WHERE ri.receta_id = ?
            ORDER BY i.nombre
            """,
            (receta_id,),
        ).fetchall()
        return [
            IngredienteReceta(
                ingrediente=Ingrediente(
                    id=row["ingrediente_id"], nombre=row["ingrediente_nombre"]
                ),
                cantidad=row["cantidad"],
                unidad=row["unidad"],
            )
            for row in rows
        ]

    def buscar_recetas_por_ingrediente(self, texto: str) -> list[int]:
        """Devuelve ids de recetas que contienen un ingrediente que matchea `texto`."""
        rows = self._conn.execute(
            """
            SELECT DISTINCT ri.receta_id
            FROM receta_ingrediente ri
            JOIN ingrediente i ON i.id = ri.ingrediente_id
            WHERE i.nombre LIKE ?
            """,
            (f"%{texto.strip().lower()}%",),
        ).fetchall()
        return [row["receta_id"] for row in rows]

"""Modelo y repositorio de Receta.

`RecetaRepository` coordina también los pasos y los ingredientes de la
receta (a través de `RecetaIngredienteRepository`), para que el controlador
pueda crear/editar una receta completa con una sola llamada.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone

from recetas_app.models.ingrediente import IngredienteReceta, RecetaIngredienteRepository

DIFICULTADES_VALIDAS = ("fácil", "media", "difícil")
TIPOS_COMIDA_VALIDOS = ("desayuno", "almuerzo", "cena")


@dataclass
class Paso:
    numero_orden: int
    descripcion: str
    id: int | None = None


@dataclass
class Receta:
    nombre: str
    descripcion: str | None = None
    categoria_id: int | None = None
    tiempo_preparacion_min: int | None = None
    porciones: int | None = None
    dificultad: str | None = None
    tipo_comida: str | None = None
    favorita: bool = False
    foto: str | None = None
    id: int | None = None
    fecha_creacion: str | None = None
    pasos: list[Paso] = field(default_factory=list)
    ingredientes: list[IngredienteReceta] = field(default_factory=list)

    @staticmethod
    def from_row(row: sqlite3.Row) -> "Receta":
        return Receta(
            id=row["id"],
            nombre=row["nombre"],
            descripcion=row["descripcion"],
            categoria_id=row["categoria_id"],
            tiempo_preparacion_min=row["tiempo_preparacion_min"],
            porciones=row["porciones"],
            dificultad=row["dificultad"],
            tipo_comida=row["tipo_comida"],
            favorita=bool(row["favorita"]),
            foto=row["foto"],
            fecha_creacion=row["fecha_creacion"],
        )


class RecetaRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._conn = connection
        self._ri_repo = RecetaIngredienteRepository(connection)

    # -- Creación / actualización -------------------------------------

    def crear(self, receta: Receta) -> Receta:
        fecha_creacion = datetime.now(timezone.utc).isoformat()
        cursor = self._conn.execute(
            """
            INSERT INTO receta
                (nombre, descripcion, categoria_id, tiempo_preparacion_min,
                 porciones, dificultad, tipo_comida, favorita, foto, fecha_creacion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                receta.nombre,
                receta.descripcion,
                receta.categoria_id,
                receta.tiempo_preparacion_min,
                receta.porciones,
                receta.dificultad,
                receta.tipo_comida,
                int(receta.favorita),
                receta.foto,
                fecha_creacion,
            ),
        )
        self._conn.commit()
        receta_id = cursor.lastrowid
        receta.id = receta_id
        receta.fecha_creacion = fecha_creacion

        self._guardar_pasos(receta_id, receta.pasos)
        self._ri_repo.reemplazar_ingredientes(receta_id, receta.ingredientes)
        return receta

    def actualizar(self, receta: Receta) -> None:
        if receta.id is None:
            raise ValueError("No se puede actualizar una receta sin id")
        self._conn.execute(
            """
            UPDATE receta
            SET nombre = ?, descripcion = ?, categoria_id = ?,
                tiempo_preparacion_min = ?, porciones = ?, dificultad = ?,
                tipo_comida = ?, favorita = ?, foto = ?
            WHERE id = ?
            """,
            (
                receta.nombre,
                receta.descripcion,
                receta.categoria_id,
                receta.tiempo_preparacion_min,
                receta.porciones,
                receta.dificultad,
                receta.tipo_comida,
                int(receta.favorita),
                receta.foto,
                receta.id,
            ),
        )
        self._conn.commit()
        self._guardar_pasos(receta.id, receta.pasos)
        self._ri_repo.reemplazar_ingredientes(receta.id, receta.ingredientes)

    def eliminar(self, receta_id: int) -> None:
        self._conn.execute("DELETE FROM receta WHERE id = ?", (receta_id,))
        self._conn.commit()

    def toggle_favorita(self, receta_id: int) -> bool:
        """Invierte el estado de favorita y devuelve el nuevo valor."""
        row = self._conn.execute(
            "SELECT favorita FROM receta WHERE id = ?", (receta_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"No existe la receta con id {receta_id}")
        nuevo_valor = 0 if row["favorita"] else 1
        self._conn.execute(
            "UPDATE receta SET favorita = ? WHERE id = ?", (nuevo_valor, receta_id)
        )
        self._conn.commit()
        return bool(nuevo_valor)

    # -- Lectura ---------------------------------------------------------

    def listar(
        self,
        categoria_id: int | None = None,
        dificultad: str | None = None,
        tipo_comida: str | None = None,
    ) -> list[Receta]:
        query = "SELECT * FROM receta"
        condiciones = []
        params: list[object] = []
        if categoria_id is not None:
            condiciones.append("categoria_id = ?")
            params.append(categoria_id)
        if dificultad is not None:
            condiciones.append("dificultad = ?")
            params.append(dificultad)
        if tipo_comida is not None:
            condiciones.append("tipo_comida = ?")
            params.append(tipo_comida)
        if condiciones:
            query += " WHERE " + " AND ".join(condiciones)
        query += " ORDER BY nombre"

        rows = self._conn.execute(query, params).fetchall()
        return [Receta.from_row(row) for row in rows]

    def obtener_por_id(self, receta_id: int) -> Receta | None:
        row = self._conn.execute(
            "SELECT * FROM receta WHERE id = ?", (receta_id,)
        ).fetchone()
        if row is None:
            return None
        receta = Receta.from_row(row)
        receta.pasos = self._obtener_pasos(receta_id)
        receta.ingredientes = self._ri_repo.listar_por_receta(receta_id)
        return receta

    def buscar_por_nombre(self, texto: str) -> list[Receta]:
        rows = self._conn.execute(
            "SELECT * FROM receta WHERE nombre LIKE ? ORDER BY nombre",
            (f"%{texto.strip()}%",),
        ).fetchall()
        return [Receta.from_row(row) for row in rows]

    def buscar_por_ids(self, ids: list[int]) -> list[Receta]:
        if not ids:
            return []
        placeholders = ",".join("?" for _ in ids)
        rows = self._conn.execute(
            f"SELECT * FROM receta WHERE id IN ({placeholders}) ORDER BY nombre",
            ids,
        ).fetchall()
        return [Receta.from_row(row) for row in rows]

    # -- Helpers privados de pasos ----------------------------------------

    def _guardar_pasos(self, receta_id: int, pasos: list[Paso]) -> None:
        self._conn.execute("DELETE FROM paso WHERE receta_id = ?", (receta_id,))
        for paso in pasos:
            self._conn.execute(
                "INSERT INTO paso (receta_id, numero_orden, descripcion) VALUES (?, ?, ?)",
                (receta_id, paso.numero_orden, paso.descripcion),
            )
        self._conn.commit()

    def _obtener_pasos(self, receta_id: int) -> list[Paso]:
        rows = self._conn.execute(
            "SELECT id, numero_orden, descripcion FROM paso "
            "WHERE receta_id = ? ORDER BY numero_orden",
            (receta_id,),
        ).fetchall()
        return [
            Paso(id=row["id"], numero_orden=row["numero_orden"], descripcion=row["descripcion"])
            for row in rows
        ]

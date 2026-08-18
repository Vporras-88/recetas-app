"""Vista para categorías: listados y captura de datos de entrada."""

from __future__ import annotations

from recetas_app.models import Categoria
from recetas_app.views.menu_view import leer_texto, mostrar_mensaje, mostrar_titulo


def mostrar_listado_categorias(categorias: list[Categoria]) -> None:
    mostrar_titulo("Categorías")
    if not categorias:
        mostrar_mensaje("Todavía no hay categorías registradas.")
        return
    for categoria in categorias:
        print(f" [{categoria.id}] {categoria.nombre}")


def pedir_nombre_categoria() -> str:
    return leer_texto("Nombre de la categoría")

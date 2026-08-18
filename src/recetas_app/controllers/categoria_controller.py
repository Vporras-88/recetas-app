"""Controlador de categorías: conecta la vista con el repositorio."""

from __future__ import annotations

import sqlite3

from recetas_app.models import CategoriaRepository
from recetas_app.views import categoria_view
from recetas_app.views.menu_view import mostrar_error, mostrar_mensaje, mostrar_menu, pausar


class CategoriaController:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._repo = CategoriaRepository(connection)

    def menu(self) -> None:
        opciones = {"1": "Listar", "2": "Crear nueva", "0": "Volver"}
        while True:
            opcion = mostrar_menu("Categorías", opciones)
            if opcion == "1":
                self.listar()
            elif opcion == "2":
                self.crear()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción no válida.")

    def listar(self) -> None:
        categorias = self._repo.listar()
        categoria_view.mostrar_listado_categorias(categorias)
        pausar()

    def crear(self) -> None:
        nombre = categoria_view.pedir_nombre_categoria()
        if self._repo.existe_nombre(nombre):
            mostrar_error(f"Ya existe una categoría llamada '{nombre}'.")
            return
        categoria = self._repo.crear(nombre)
        mostrar_mensaje(f"Categoría '{categoria.nombre}' creada con id {categoria.id}.")

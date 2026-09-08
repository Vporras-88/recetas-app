"""Controlador principal: bucle del menú de nivel superior."""

from __future__ import annotations

import sqlite3

from recetas_app.controllers.categoria_controller import CategoriaController
from recetas_app.controllers.receta_controller import RecetaController
from recetas_app.views.menu_view import mostrar_error, mostrar_mensaje, mostrar_menu


class AppController:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._recetas_controller = RecetaController(connection)
        self._categorias_controller = CategoriaController(connection)

    def run(self) -> None:
        opciones = {
            "1": "Recetas",
            "2": "Categorías",
            "3": "Buscar",
            "0": "Salir",
        }
        mostrar_mensaje("🍳 Bienvenido/a a la app de Recetas de Cocina.")
        while True:
            opcion = mostrar_menu("Menú Principal", opciones)
            if opcion == "1":
                self._recetas_controller.menu()
            elif opcion == "2":
                self._categorias_controller.menu()
            elif opcion == "3":
                self._recetas_controller.buscar()
            elif opcion == "0":
                mostrar_mensaje("¡Hasta la próxima!")
                return
            else:
                mostrar_error("Opción no válida.")

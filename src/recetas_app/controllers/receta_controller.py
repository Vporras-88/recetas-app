"""Controlador de recetas: orquesta modelo y vista para el CRUD de recetas."""

from __future__ import annotations

import sqlite3

from recetas_app.models import (
    CategoriaRepository,
    IngredienteReceta,
    IngredienteRepository,
    Paso,
    Receta,
    RecetaIngredienteRepository,
    RecetaRepository,
)
from recetas_app.views import receta_view
from recetas_app.views.menu_view import (
    confirmar,
    mostrar_error,
    mostrar_mensaje,
    mostrar_menu,
    pausar,
)


class RecetaController:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._recetas = RecetaRepository(connection)
        self._categorias = CategoriaRepository(connection)
        self._ingredientes = IngredienteRepository(connection)
        self._receta_ingredientes = RecetaIngredienteRepository(connection)

    def menu(self) -> None:
        opciones = {
            "1": "Listar todas",
            "2": "Ver detalle",
            "3": "Crear nueva",
            "4": "Editar",
            "5": "Eliminar",
            "6": "Marcar/desmarcar favorita",
            "7": "Filtrar (categoría / dificultad)",
            "0": "Volver",
        }
        while True:
            opcion = mostrar_menu("Recetas", opciones)
            if opcion == "1":
                self.listar()
            elif opcion == "2":
                self.ver_detalle()
            elif opcion == "3":
                self.crear()
            elif opcion == "4":
                self.editar()
            elif opcion == "5":
                self.eliminar()
            elif opcion == "6":
                self.toggle_favorita()
            elif opcion == "7":
                self.filtrar()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción no válida.")

    # -- Acciones ----------------------------------------------------

    def listar(self, recetas: list[Receta] | None = None) -> None:
        if recetas is None:
            recetas = self._recetas.listar()
        receta_view.mostrar_listado_recetas(recetas, self._nombres_categoria())
        pausar()

    def ver_detalle(self) -> None:
        receta_id = receta_view.pedir_id_receta()
        receta = self._recetas.obtener_por_id(receta_id)
        if receta is None:
            mostrar_error(f"No existe ninguna receta con id {receta_id}.")
            return
        nombre_categoria = self._nombre_categoria(receta.categoria_id)
        receta_view.mostrar_detalle_receta(receta, nombre_categoria)
        pausar()

    def crear(self) -> None:
        datos = receta_view.pedir_datos_basicos_receta()
        categoria_id = receta_view.pedir_categoria_opcional(self._categorias.listar())
        ingredientes = self._pedir_ingredientes_resueltos()
        pasos = self._construir_pasos(receta_view.pedir_pasos())

        receta = Receta(
            nombre=datos["nombre"],
            descripcion=datos["descripcion"],
            categoria_id=categoria_id,
            tiempo_preparacion_min=datos["tiempo_preparacion_min"],
            porciones=datos["porciones"],
            dificultad=datos["dificultad"],
            ingredientes=ingredientes,
            pasos=pasos,
        )
        receta = self._recetas.crear(receta)
        mostrar_mensaje(f"Receta '{receta.nombre}' creada con id {receta.id}.")

    def editar(self) -> None:
        receta_id = receta_view.pedir_id_receta()
        actual = self._recetas.obtener_por_id(receta_id)
        if actual is None:
            mostrar_error(f"No existe ninguna receta con id {receta_id}.")
            return

        mostrar_mensaje("Deja un campo en blanco (Enter) para conservar el valor actual.")
        datos = receta_view.pedir_datos_basicos_receta(actual=actual)

        mostrar_mensaje("Para la categoría e ingredientes, vuelve a indicarlos por completo.")
        categoria_id = receta_view.pedir_categoria_opcional(self._categorias.listar())
        ingredientes = self._pedir_ingredientes_resueltos()
        pasos = self._construir_pasos(receta_view.pedir_pasos())

        actual.nombre = datos["nombre"]
        actual.descripcion = datos["descripcion"]
        actual.categoria_id = categoria_id
        actual.tiempo_preparacion_min = datos["tiempo_preparacion_min"]
        actual.porciones = datos["porciones"]
        actual.dificultad = datos["dificultad"]
        actual.ingredientes = ingredientes
        actual.pasos = pasos

        self._recetas.actualizar(actual)
        mostrar_mensaje(f"Receta '{actual.nombre}' actualizada.")

    def eliminar(self) -> None:
        receta_id = receta_view.pedir_id_receta()
        receta = self._recetas.obtener_por_id(receta_id)
        if receta is None:
            mostrar_error(f"No existe ninguna receta con id {receta_id}.")
            return
        if not confirmar(f"¿Seguro que quieres eliminar '{receta.nombre}'?"):
            mostrar_mensaje("Operación cancelada.")
            return
        self._recetas.eliminar(receta_id)
        mostrar_mensaje(f"Receta '{receta.nombre}' eliminada.")

    def toggle_favorita(self) -> None:
        receta_id = receta_view.pedir_id_receta()
        receta = self._recetas.obtener_por_id(receta_id)
        if receta is None:
            mostrar_error(f"No existe ninguna receta con id {receta_id}.")
            return
        nuevo_valor = self._recetas.toggle_favorita(receta_id)
        estado = "marcada como favorita" if nuevo_valor else "desmarcada como favorita"
        mostrar_mensaje(f"Receta '{receta.nombre}' {estado}.")

    def filtrar(self) -> None:
        categoria_id = receta_view.pedir_categoria_opcional(self._categorias.listar())
        dificultad = receta_view.pedir_dificultad_filtro()
        recetas = self._recetas.listar(categoria_id=categoria_id, dificultad=dificultad)
        self.listar(recetas)

    def buscar(self) -> None:
        opciones = {"1": "Por nombre", "2": "Por ingrediente", "0": "Volver"}
        opcion = mostrar_menu("Buscar recetas", opciones)
        if opcion == "1":
            texto = receta_view.pedir_texto_busqueda("Nombre a buscar")
            recetas = self._recetas.buscar_por_nombre(texto)
        elif opcion == "2":
            texto = receta_view.pedir_texto_busqueda("Ingrediente a buscar")
            ids = self._receta_ingredientes.buscar_recetas_por_ingrediente(texto)
            recetas = self._recetas.buscar_por_ids(ids)
        else:
            return
        self.listar(recetas)

    # -- Helpers privados ----------------------------------------------

    def _pedir_ingredientes_resueltos(self) -> list[IngredienteReceta]:
        """Pide ingredientes por nombre y los resuelve/crea contra el catálogo."""
        entradas = receta_view.pedir_ingredientes()
        resultado = []
        for nombre, cantidad, unidad in entradas:
            ingrediente = self._ingredientes.obtener_o_crear(nombre)
            resultado.append(
                IngredienteReceta(ingrediente=ingrediente, cantidad=cantidad, unidad=unidad)
            )
        return resultado

    @staticmethod
    def _construir_pasos(descripciones: list[str]) -> list[Paso]:
        return [
            Paso(numero_orden=i, descripcion=descripcion)
            for i, descripcion in enumerate(descripciones, start=1)
        ]

    def _nombres_categoria(self) -> dict[int, str]:
        return {categoria.id: categoria.nombre for categoria in self._categorias.listar()}

    def _nombre_categoria(self, categoria_id: int | None) -> str | None:
        if categoria_id is None:
            return None
        categoria = self._categorias.obtener_por_id(categoria_id)
        return categoria.nombre if categoria else None

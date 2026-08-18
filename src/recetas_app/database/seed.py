"""Datos de ejemplo para que la app no arranque vacía la primera vez."""

from __future__ import annotations

import sqlite3

from recetas_app.models import (
    CategoriaRepository,
    IngredienteReceta,
    IngredienteRepository,
    Paso,
    Receta,
    RecetaRepository,
)


def seed_if_empty(connection: sqlite3.Connection) -> None:
    """Inserta un par de recetas de ejemplo si la base de datos está vacía."""
    recetas_repo = RecetaRepository(connection)
    if recetas_repo.listar():
        return  # ya hay datos: no tocar nada

    categorias_repo = CategoriaRepository(connection)
    ingredientes_repo = IngredienteRepository(connection)

    postres = categorias_repo.crear("Postres")
    sopas = categorias_repo.crear("Sopas")

    harina = ingredientes_repo.obtener_o_crear("harina")
    azucar = ingredientes_repo.obtener_o_crear("azúcar")
    huevo = ingredientes_repo.obtener_o_crear("huevo")
    cebolla = ingredientes_repo.obtener_o_crear("cebolla")
    caldo = ingredientes_repo.obtener_o_crear("caldo de verduras")

    recetas_repo.crear(
        Receta(
            nombre="Bizcocho clásico",
            descripcion="Un bizcocho esponjoso ideal para el desayuno o la merienda.",
            categoria_id=postres.id,
            tiempo_preparacion_min=50,
            porciones=8,
            dificultad="fácil",
            ingredientes=[
                IngredienteReceta(ingrediente=harina, cantidad=250, unidad="g"),
                IngredienteReceta(ingrediente=azucar, cantidad=200, unidad="g"),
                IngredienteReceta(ingrediente=huevo, cantidad=3, unidad="unidad"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Precalentar el horno a 180°C."),
                Paso(numero_orden=2, descripcion="Batir los huevos con el azúcar."),
                Paso(numero_orden=3, descripcion="Añadir la harina y mezclar."),
                Paso(numero_orden=4, descripcion="Hornear 35-40 minutos."),
            ],
        )
    )

    recetas_repo.crear(
        Receta(
            nombre="Sopa de cebolla",
            descripcion="Sopa reconfortante para los días fríos.",
            categoria_id=sopas.id,
            tiempo_preparacion_min=40,
            porciones=4,
            dificultad="media",
            ingredientes=[
                IngredienteReceta(ingrediente=cebolla, cantidad=4, unidad="unidad"),
                IngredienteReceta(ingrediente=caldo, cantidad=1, unidad="litro"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Cortar la cebolla en juliana fina."),
                Paso(numero_orden=2, descripcion="Sofreír la cebolla hasta dorar."),
                Paso(numero_orden=3, descripcion="Añadir el caldo y cocer 20 minutos."),
            ],
        )
    )

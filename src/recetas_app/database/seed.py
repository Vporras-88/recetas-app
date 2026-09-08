"""Datos de ejemplo para que la app no arranque vacía la primera vez."""

from __future__ import annotations

import sqlite3

from recetas_app.models import (
    Categoria,
    CategoriaRepository,
    Ingrediente,
    IngredienteReceta,
    IngredienteRepository,
    Paso,
    Receta,
    RecetaRepository,
)


def seed_if_empty(connection: sqlite3.Connection) -> None:
    """Inserta un conjunto de recetas de ejemplo si la base de datos está vacía."""
    recetas_repo = RecetaRepository(connection)
    if recetas_repo.listar():
        return  # ya hay datos: no tocar nada

    categorias_repo = CategoriaRepository(connection)
    ingredientes_repo = IngredienteRepository(connection)

    categorias = {
        nombre: categorias_repo.crear(nombre)
        for nombre in (
            "Postres",
            "Sopas",
            "Ensaladas",
            "Platos principales",
            "Aperitivos",
            "Vegetariano",
        )
    }

    def ing(nombre: str) -> Ingrediente:
        return ingredientes_repo.obtener_o_crear(nombre)

    def crear(receta: Receta) -> None:
        recetas_repo.crear(receta)

    crear(
        Receta(
            nombre="Bizcocho clásico",
            descripcion="Un bizcocho esponjoso ideal para el desayuno o la merienda.",
            categoria_id=categorias["Postres"].id,
            tiempo_preparacion_min=50,
            porciones=8,
            dificultad="fácil",
            tipo_comida="desayuno",
            favorita=True,
            foto="seed-bizcocho-clasico.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("harina"), cantidad=250, unidad="g"),
                IngredienteReceta(ingrediente=ing("azúcar"), cantidad=200, unidad="g"),
                IngredienteReceta(ingrediente=ing("huevo"), cantidad=3, unidad="unidad"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Precalentar el horno a 180°C."),
                Paso(numero_orden=2, descripcion="Batir los huevos con el azúcar."),
                Paso(numero_orden=3, descripcion="Añadir la harina y mezclar."),
                Paso(numero_orden=4, descripcion="Hornear 35-40 minutos."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Sopa de cebolla",
            descripcion="Sopa reconfortante para los días fríos.",
            categoria_id=categorias["Sopas"].id,
            tiempo_preparacion_min=40,
            porciones=4,
            dificultad="media",
            tipo_comida="cena",
            foto="seed-sopa-de-cebolla.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("cebolla"), cantidad=4, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("caldo de verduras"), cantidad=1, unidad="litro"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Cortar la cebolla en juliana fina."),
                Paso(numero_orden=2, descripcion="Sofreír la cebolla hasta dorar."),
                Paso(numero_orden=3, descripcion="Añadir el caldo y cocer 20 minutos."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Ensalada César",
            descripcion="Ensalada fresca con pollo, parmesano y aderezo César.",
            categoria_id=categorias["Ensaladas"].id,
            tiempo_preparacion_min=20,
            porciones=2,
            dificultad="fácil",
            tipo_comida="almuerzo",
            foto="seed-ensalada-cesar.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("lechuga romana"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("pechuga de pollo"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("queso parmesano"), cantidad=50, unidad="g"),
                IngredienteReceta(ingrediente=ing("picatostes"), cantidad=1, unidad="taza"),
                IngredienteReceta(ingrediente=ing("salsa césar"), cantidad=3, unidad="cucharada"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Cocinar y trocear la pechuga de pollo."),
                Paso(numero_orden=2, descripcion="Lavar y trocear la lechuga."),
                Paso(numero_orden=3, descripcion="Mezclar todo con la salsa y el parmesano."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Pasta al pesto",
            descripcion="Pasta rápida con salsa de albahaca, piñones y parmesano.",
            categoria_id=categorias["Platos principales"].id,
            tiempo_preparacion_min=25,
            porciones=4,
            dificultad="fácil",
            tipo_comida="almuerzo",
            favorita=True,
            foto="seed-pasta-al-pesto.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("pasta"), cantidad=400, unidad="g"),
                IngredienteReceta(ingrediente=ing("albahaca fresca"), cantidad=1, unidad="taza"),
                IngredienteReceta(ingrediente=ing("piñones"), cantidad=30, unidad="g"),
                IngredienteReceta(ingrediente=ing("queso parmesano"), cantidad=40, unidad="g"),
                IngredienteReceta(ingrediente=ing("aceite de oliva"), cantidad=100, unidad="ml"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Cocer la pasta según el paquete."),
                Paso(
                    numero_orden=2,
                    descripcion="Triturar la albahaca, los piñones, el parmesano y el aceite.",
                ),
                Paso(numero_orden=3, descripcion="Mezclar la pasta escurrida con el pesto."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Guacamole",
            descripcion="Aperitivo mexicano cremoso a base de aguacate.",
            categoria_id=categorias["Aperitivos"].id,
            tiempo_preparacion_min=15,
            porciones=4,
            dificultad="fácil",
            tipo_comida="cena",
            foto="seed-guacamole.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("aguacate"), cantidad=3, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("lima"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("tomate"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("cebolla"), cantidad=0.5, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("cilantro"), cantidad=1, unidad="cucharada"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Machacar los aguacates con un tenedor."),
                Paso(numero_orden=2, descripcion="Picar finamente el tomate, la cebolla y el cilantro."),
                Paso(numero_orden=3, descripcion="Mezclar todo con el zumo de lima y salpimentar."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Tarta de manzana",
            descripcion="Tarta clásica de manzana con base crujiente.",
            categoria_id=categorias["Postres"].id,
            tiempo_preparacion_min=75,
            porciones=8,
            dificultad="difícil",
            foto="seed-tarta-de-manzana.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("manzana"), cantidad=5, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("masa quebrada"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("azúcar"), cantidad=100, unidad="g"),
                IngredienteReceta(ingrediente=ing("canela"), cantidad=1, unidad="cucharadita"),
                IngredienteReceta(ingrediente=ing("mantequilla"), cantidad=30, unidad="g"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Precalentar el horno a 190°C."),
                Paso(numero_orden=2, descripcion="Forrar el molde con la masa quebrada."),
                Paso(
                    numero_orden=3,
                    descripcion="Pelar y laminar las manzanas, mezclar con azúcar y canela.",
                ),
                Paso(numero_orden=4, descripcion="Colocar las manzanas sobre la masa con copos de mantequilla."),
                Paso(numero_orden=5, descripcion="Hornear 45-50 minutos hasta dorar."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Curry de garbanzos",
            descripcion="Plato vegetariano especiado, cremoso y reconfortante.",
            categoria_id=categorias["Vegetariano"].id,
            tiempo_preparacion_min=35,
            porciones=4,
            dificultad="media",
            tipo_comida="cena",
            foto="seed-curry-de-garbanzos.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("garbanzos cocidos"), cantidad=400, unidad="g"),
                IngredienteReceta(ingrediente=ing("leche de coco"), cantidad=400, unidad="ml"),
                IngredienteReceta(ingrediente=ing("cebolla"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("curry en polvo"), cantidad=2, unidad="cucharada"),
                IngredienteReceta(ingrediente=ing("tomate triturado"), cantidad=200, unidad="g"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Sofreír la cebolla picada."),
                Paso(numero_orden=2, descripcion="Añadir el curry en polvo y el tomate triturado."),
                Paso(numero_orden=3, descripcion="Incorporar los garbanzos y la leche de coco."),
                Paso(numero_orden=4, descripcion="Cocer a fuego medio 15-20 minutos."),
            ],
        )
    )

    crear(
        Receta(
            nombre="Gazpacho andaluz",
            descripcion="Sopa fría de tomate, ideal para el verano.",
            categoria_id=categorias["Sopas"].id,
            tiempo_preparacion_min=15,
            porciones=4,
            dificultad="fácil",
            tipo_comida="almuerzo",
            foto="seed-gazpacho-andaluz.jpg",
            ingredientes=[
                IngredienteReceta(ingrediente=ing("tomate"), cantidad=1, unidad="kg"),
                IngredienteReceta(ingrediente=ing("pimiento verde"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("pepino"), cantidad=1, unidad="unidad"),
                IngredienteReceta(ingrediente=ing("ajo"), cantidad=1, unidad="diente"),
                IngredienteReceta(ingrediente=ing("aceite de oliva"), cantidad=60, unidad="ml"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Trocear todas las verduras."),
                Paso(numero_orden=2, descripcion="Triturar todo junto con el aceite, sal y vinagre."),
                Paso(numero_orden=3, descripcion="Colar si se desea una textura más fina y enfriar."),
            ],
        )
    )

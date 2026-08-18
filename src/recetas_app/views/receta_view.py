"""Vista para recetas: listados, detalle y formularios de entrada.

Todo lo que esta vista pide al usuario se devuelve como datos simples
(dicts, tuplas, listas); es el controlador quien decide qué hacer con
ellos y quien construye/guarda los objetos del modelo.
"""

from __future__ import annotations

from recetas_app.models import DIFICULTADES_VALIDAS, Categoria, Receta
from recetas_app.views.menu_view import (
    leer_decimal,
    leer_entero,
    leer_opcion_de_lista,
    leer_texto,
    mostrar_mensaje,
    mostrar_titulo,
)


def mostrar_listado_recetas(
    recetas: list[Receta], nombres_categoria: dict[int, str]
) -> None:
    mostrar_titulo("Recetas")
    if not recetas:
        mostrar_mensaje("No hay recetas para mostrar.")
        return
    for receta in recetas:
        categoria = nombres_categoria.get(receta.categoria_id, "sin categoría")
        estrella = "⭐" if receta.favorita else "  "
        tiempo = f"{receta.tiempo_preparacion_min} min" if receta.tiempo_preparacion_min else "-"
        print(
            f" {estrella} [{receta.id}] {receta.nombre}  "
            f"({categoria}, {tiempo}, {receta.dificultad or '-'})"
        )


def mostrar_detalle_receta(receta: Receta, nombre_categoria: str | None) -> None:
    mostrar_titulo(f"Receta: {receta.nombre}")
    print(f"Categoría:   {nombre_categoria or 'sin categoría'}")
    print(f"Tiempo prep: {receta.tiempo_preparacion_min or '-'} min")
    print(f"Porciones:   {receta.porciones or '-'}")
    print(f"Dificultad:  {receta.dificultad or '-'}")
    print(f"Favorita:    {'sí' if receta.favorita else 'no'}")
    if receta.descripcion:
        print(f"\n{receta.descripcion}")

    print("\nIngredientes:")
    if not receta.ingredientes:
        print("  (sin ingredientes registrados)")
    for item in receta.ingredientes:
        cantidad = f"{item.cantidad} " if item.cantidad else ""
        unidad = f"{item.unidad} " if item.unidad else ""
        print(f"  - {cantidad}{unidad}{item.ingrediente.nombre}")

    print("\nPreparación:")
    if not receta.pasos:
        print("  (sin pasos registrados)")
    for paso in receta.pasos:
        print(f"  {paso.numero_orden}. {paso.descripcion}")


def pedir_id_receta(etiqueta: str = "Id de la receta") -> int:
    return leer_entero(etiqueta, obligatorio=True)


def pedir_datos_basicos_receta(actual: Receta | None = None) -> dict:
    """Pide los campos escalares de la receta (sin ingredientes ni pasos)."""
    return {
        "nombre": leer_texto("Nombre", actual=actual.nombre if actual else None),
        "descripcion": leer_texto(
            "Descripción",
            obligatorio=False,
            actual=actual.descripcion if actual else None,
        ),
        "tiempo_preparacion_min": leer_entero(
            "Tiempo de preparación (min)",
            obligatorio=False,
            actual=actual.tiempo_preparacion_min if actual else None,
        ),
        "porciones": leer_entero(
            "Porciones", obligatorio=False, actual=actual.porciones if actual else None
        ),
        "dificultad": leer_opcion_de_lista(
            "Dificultad",
            list(DIFICULTADES_VALIDAS),
            actual=actual.dificultad if actual else None,
        ),
    }


def pedir_categoria_opcional(categorias: list[Categoria]) -> int | None:
    if not categorias:
        mostrar_mensaje("No hay categorías creadas todavía; la receta quedará sin categoría.")
        return None
    print("\nCategorías disponibles:")
    for categoria in categorias:
        print(f"  [{categoria.id}] {categoria.nombre}")
    valor = leer_entero("Id de categoría (Enter para ninguna)", obligatorio=False)
    return valor


def pedir_ingredientes() -> list[tuple[str, float | None, str | None]]:
    """Pide ingredientes uno a uno hasta que el usuario deja el nombre en blanco."""
    print("\nIngredientes (deja el nombre en blanco para terminar):")
    ingredientes: list[tuple[str, float | None, str | None]] = []
    while True:
        nombre = leer_texto("  Nombre del ingrediente", obligatorio=False)
        if not nombre:
            break
        cantidad = leer_decimal("  Cantidad", obligatorio=False)
        unidad = leer_texto("  Unidad (g, ml, taza...)", obligatorio=False)
        ingredientes.append((nombre, cantidad, unidad))
    return ingredientes


def pedir_pasos() -> list[str]:
    """Pide pasos de preparación uno a uno hasta línea en blanco."""
    print("\nPasos de preparación (deja la descripción en blanco para terminar):")
    pasos: list[str] = []
    while True:
        descripcion = leer_texto(f"  Paso {len(pasos) + 1}", obligatorio=False)
        if not descripcion:
            break
        pasos.append(descripcion)
    return pasos


def pedir_dificultad_filtro() -> str | None:
    opciones_texto = "/".join(DIFICULTADES_VALIDAS)
    while True:
        valor = input(f"Dificultad ({opciones_texto}) (Enter para no filtrar): ").strip().lower()
        if not valor:
            return None
        if valor in DIFICULTADES_VALIDAS:
            return valor
        print(f"  Opción no válida. Elige una de: {opciones_texto}")


def pedir_texto_busqueda(etiqueta: str) -> str:
    return leer_texto(etiqueta)

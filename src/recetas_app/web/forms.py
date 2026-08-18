"""Parseo/formateo de los campos de texto libre del formulario web de recetas.

Los ingredientes y pasos se capturan como texto plano (un elemento por
línea) en lugar de campos dinámicos con JavaScript, para mantener el
formulario simple y funcional sin depender de un framework de frontend.
"""

from __future__ import annotations

from recetas_app.models import IngredienteReceta, Paso


def parse_ingredientes_texto(texto: str) -> list[tuple[str, float | None, str | None]]:
    """Convierte líneas 'nombre; cantidad; unidad' en tuplas (nombre, cantidad, unidad).

    La cantidad y la unidad son opcionales; basta con el nombre.
    """
    resultado: list[tuple[str, float | None, str | None]] = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        partes = [p.strip() for p in linea.split(";")]
        nombre = partes[0]
        if not nombre:
            continue
        cantidad = None
        if len(partes) > 1 and partes[1]:
            try:
                cantidad = float(partes[1].replace(",", "."))
            except ValueError:
                cantidad = None
        unidad = partes[2] if len(partes) > 2 and partes[2] else None
        resultado.append((nombre, cantidad, unidad))
    return resultado


def parse_pasos_texto(texto: str) -> list[str]:
    return [linea.strip() for linea in texto.splitlines() if linea.strip()]


def construir_pasos(descripciones: list[str]) -> list[Paso]:
    return [
        Paso(numero_orden=i, descripcion=descripcion)
        for i, descripcion in enumerate(descripciones, start=1)
    ]


def formatear_ingredientes(ingredientes: list[IngredienteReceta]) -> str:
    lineas = []
    for item in ingredientes:
        cantidad = f"{item.cantidad:g}" if item.cantidad is not None else ""
        unidad = item.unidad or ""
        lineas.append(f"{item.ingrediente.nombre}; {cantidad}; {unidad}".rstrip("; "))
    return "\n".join(lineas)


def formatear_pasos(pasos: list[Paso]) -> str:
    return "\n".join(paso.descripcion for paso in pasos)

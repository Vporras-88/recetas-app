"""Parseo/formateo de los campos de texto libre del formulario web de recetas.

Los ingredientes y pasos se capturan como texto plano (un elemento por
línea) en lugar de campos dinámicos con JavaScript, para mantener el
formulario simple y funcional sin depender de un framework de frontend.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import UploadFile

from recetas_app.models import IngredienteReceta, Paso

UPLOADS_DIR = Path(__file__).resolve().parent / "static" / "uploads"
EXTENSIONES_FOTO_PERMITIDAS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_FOTO_BYTES = 8 * 1024 * 1024  # 8 MB

# Cabeceras (magic bytes) de los formatos de imagen soportados: comprobar el
# contenido real, no solo la extensión del nombre de archivo, evita que un
# archivo arbitrario renombrado a .jpg/.png se guarde y sirva como si fuera
# una foto válida.
_FIRMAS_IMAGEN = (
    b"\xff\xd8\xff",  # JPEG
    b"\x89PNG\r\n\x1a\n",  # PNG
    b"GIF87a",  # GIF
    b"GIF89a",  # GIF
)


class FotoInvalidaError(ValueError):
    """La foto subida supera el tamaño máximo permitido o no es una imagen válida."""


def _es_contenido_imagen_valido(cabecera: bytes) -> bool:
    if any(cabecera.startswith(firma) for firma in _FIRMAS_IMAGEN):
        return True
    return cabecera[:4] == b"RIFF" and cabecera[8:12] == b"WEBP"  # WEBP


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


def guardar_foto(archivo: UploadFile | None) -> str | None:
    """Guarda la foto subida en `static/uploads` con un nombre único.

    Devuelve el nombre de archivo generado, o `None` si no se subió ninguna
    foto nueva (el campo del formulario venía vacío).

    Se lee de forma síncrona (`archivo.file.read()`, no `await archivo.read()`)
    para que la ruta pueda seguir siendo una función `def` normal: así se
    ejecuta en el mismo hilo que la conexión SQLite de `get_db` (ver
    `database/connection.py`), que no admite usarse desde otro hilo.

    Lanza `FotoInvalidaError` si el archivo supera `MAX_FOTO_BYTES` o si su
    contenido no corresponde a ninguno de los formatos de imagen soportados
    (la extensión del nombre de archivo, por sí sola, no es de fiar).
    """
    if archivo is None or not archivo.filename:
        return None
    extension = Path(archivo.filename).suffix.lower()
    if extension not in EXTENSIONES_FOTO_PERMITIDAS:
        extension = ".jpg"
    # Se pide un byte de más que el límite para poder distinguir "el archivo
    # mide justo MAX_FOTO_BYTES" de "el archivo es más grande", sin necesidad
    # de leerlo entero.
    contenido = archivo.file.read(MAX_FOTO_BYTES + 1)
    if len(contenido) > MAX_FOTO_BYTES:
        raise FotoInvalidaError(
            f"La foto supera el tamaño máximo permitido ({MAX_FOTO_BYTES // (1024 * 1024)} MB)."
        )
    if not _es_contenido_imagen_valido(contenido):
        raise FotoInvalidaError("El archivo subido no es una imagen válida.")
    nombre_archivo = f"{uuid.uuid4().hex}{extension}"
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / nombre_archivo).write_bytes(contenido)
    return nombre_archivo


def eliminar_archivo_foto(nombre_archivo: str) -> None:
    """Borra del disco una foto guardada previamente (si existe)."""
    (UPLOADS_DIR / nombre_archivo).unlink(missing_ok=True)

"""Controlador web de recetas: rutas FastAPI que usan el Modelo y renderizan Vistas."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from recetas_app.models import (
    DIFICULTADES_VALIDAS,
    CategoriaRepository,
    IngredienteReceta,
    IngredienteRepository,
    Receta,
    RecetaIngredienteRepository,
    RecetaRepository,
)
from recetas_app.web.dependencies import get_db
from recetas_app.web.forms import (
    construir_pasos,
    formatear_ingredientes,
    formatear_pasos,
    parse_ingredientes_texto,
    parse_pasos_texto,
)

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

router = APIRouter(prefix="/recetas", tags=["recetas"])
templates = Jinja2Templates(directory=TEMPLATES_DIR)


def _nombres_categoria(connection) -> dict[int, str]:
    return {c.id: c.nombre for c in CategoriaRepository(connection).listar()}


@router.get("", response_class=HTMLResponse)
def listar(
    request: Request,
    q: str = "",
    ingrediente: str = "",
    categoria_id: str = "",
    dificultad: str = "",
    connection=Depends(get_db),
):
    recetas_repo = RecetaRepository(connection)
    categoria_id_val = int(categoria_id) if categoria_id else None
    dificultad_val = dificultad or None

    if q:
        recetas = recetas_repo.buscar_por_nombre(q)
    elif ingrediente:
        ids = RecetaIngredienteRepository(connection).buscar_recetas_por_ingrediente(ingrediente)
        recetas = recetas_repo.buscar_por_ids(ids)
    else:
        recetas = recetas_repo.listar(categoria_id=categoria_id_val, dificultad=dificultad_val)

    if q or ingrediente:
        # buscar_por_nombre / buscar_por_ids no aplican filtros extra: se hace aquí.
        if categoria_id_val is not None:
            recetas = [r for r in recetas if r.categoria_id == categoria_id_val]
        if dificultad_val is not None:
            recetas = [r for r in recetas if r.dificultad == dificultad_val]

    return templates.TemplateResponse(
        request,
        "recetas_list.html",
        {
            "recetas": recetas,
            "nombres_categoria": _nombres_categoria(connection),
            "categorias": CategoriaRepository(connection).listar(),
            "dificultades": DIFICULTADES_VALIDAS,
            "filtros": {
                "q": q,
                "ingrediente": ingrediente,
                "categoria_id": categoria_id_val,
                "dificultad": dificultad_val,
            },
        },
    )


@router.get("/nueva", response_class=HTMLResponse)
def form_nueva(request: Request, connection=Depends(get_db)):
    return templates.TemplateResponse(
        request,
        "receta_form.html",
        {
            "receta": None,
            "categorias": CategoriaRepository(connection).listar(),
            "dificultades": DIFICULTADES_VALIDAS,
            "ingredientes_texto": "",
            "pasos_texto": "",
        },
    )


@router.post("/nueva")
def crear(
    nombre: str = Form(...),
    descripcion: str = Form(""),
    categoria_id: str = Form(""),
    tiempo_preparacion_min: str = Form(""),
    porciones: str = Form(""),
    dificultad: str = Form(...),
    ingredientes: str = Form(""),
    pasos: str = Form(""),
    connection=Depends(get_db),
):
    error = _validar_datos_receta(nombre, dificultad)
    if error:
        return RedirectResponse(f"/recetas/nueva?error={quote(error)}", status_code=303)

    receta = _receta_desde_formulario(
        connection,
        nombre=nombre,
        descripcion=descripcion,
        categoria_id=categoria_id,
        tiempo_preparacion_min=tiempo_preparacion_min,
        porciones=porciones,
        dificultad=dificultad,
        ingredientes=ingredientes,
        pasos=pasos,
    )
    creada = RecetaRepository(connection).crear(receta)
    return RedirectResponse(
        f"/recetas/{creada.id}?msg={quote(f'Receta {creada.nombre!r} creada.')}",
        status_code=303,
    )


@router.get("/{receta_id}", response_class=HTMLResponse)
def detalle(request: Request, receta_id: int, connection=Depends(get_db)):
    receta = RecetaRepository(connection).obtener_por_id(receta_id)
    if receta is None:
        raise HTTPException(status_code=404, detail="Receta no encontrada")
    nombre_categoria = _nombres_categoria(connection).get(receta.categoria_id)
    return templates.TemplateResponse(
        request, "receta_detail.html", {"receta": receta, "nombre_categoria": nombre_categoria}
    )


@router.get("/{receta_id}/editar", response_class=HTMLResponse)
def form_editar(request: Request, receta_id: int, connection=Depends(get_db)):
    receta = RecetaRepository(connection).obtener_por_id(receta_id)
    if receta is None:
        raise HTTPException(status_code=404, detail="Receta no encontrada")
    return templates.TemplateResponse(
        request,
        "receta_form.html",
        {
            "receta": receta,
            "categorias": CategoriaRepository(connection).listar(),
            "dificultades": DIFICULTADES_VALIDAS,
            "ingredientes_texto": formatear_ingredientes(receta.ingredientes),
            "pasos_texto": formatear_pasos(receta.pasos),
        },
    )


@router.post("/{receta_id}/editar")
def editar(
    receta_id: int,
    nombre: str = Form(...),
    descripcion: str = Form(""),
    categoria_id: str = Form(""),
    tiempo_preparacion_min: str = Form(""),
    porciones: str = Form(""),
    dificultad: str = Form(...),
    ingredientes: str = Form(""),
    pasos: str = Form(""),
    connection=Depends(get_db),
):
    repo = RecetaRepository(connection)
    if repo.obtener_por_id(receta_id) is None:
        raise HTTPException(status_code=404, detail="Receta no encontrada")

    error = _validar_datos_receta(nombre, dificultad)
    if error:
        return RedirectResponse(
            f"/recetas/{receta_id}/editar?error={quote(error)}", status_code=303
        )

    receta = _receta_desde_formulario(
        connection,
        nombre=nombre,
        descripcion=descripcion,
        categoria_id=categoria_id,
        tiempo_preparacion_min=tiempo_preparacion_min,
        porciones=porciones,
        dificultad=dificultad,
        ingredientes=ingredientes,
        pasos=pasos,
    )
    receta.id = receta_id
    repo.actualizar(receta)
    return RedirectResponse(
        f"/recetas/{receta_id}?msg={quote(f'Receta {receta.nombre!r} actualizada.')}",
        status_code=303,
    )


@router.post("/{receta_id}/eliminar")
def eliminar(receta_id: int, connection=Depends(get_db)):
    repo = RecetaRepository(connection)
    receta = repo.obtener_por_id(receta_id)
    if receta is None:
        raise HTTPException(status_code=404, detail="Receta no encontrada")
    repo.eliminar(receta_id)
    return RedirectResponse(
        f"/recetas?msg={quote(f'Receta {receta.nombre!r} eliminada.')}", status_code=303
    )


@router.post("/{receta_id}/favorita")
def toggle_favorita(receta_id: int, connection=Depends(get_db)):
    repo = RecetaRepository(connection)
    if repo.obtener_por_id(receta_id) is None:
        raise HTTPException(status_code=404, detail="Receta no encontrada")
    repo.toggle_favorita(receta_id)
    return RedirectResponse(f"/recetas/{receta_id}", status_code=303)


def _validar_datos_receta(nombre: str, dificultad: str) -> str | None:
    """Valida los campos que la BD exige (NOT NULL / CHECK) antes de tocar el modelo.

    Devuelve el mensaje de error si algo no es válido, o None si todo está bien.
    """
    if not nombre.strip():
        return "El nombre de la receta no puede estar vacío."
    if dificultad not in DIFICULTADES_VALIDAS:
        opciones = ", ".join(DIFICULTADES_VALIDAS)
        return f"Dificultad no válida: debe ser una de {opciones}."
    return None


def _receta_desde_formulario(
    connection,
    *,
    nombre: str,
    descripcion: str,
    categoria_id: str,
    tiempo_preparacion_min: str,
    porciones: str,
    dificultad: str,
    ingredientes: str,
    pasos: str,
) -> Receta:
    ingredientes_repo = IngredienteRepository(connection)
    ingredientes_resueltos = []
    for ing_nombre, cantidad, unidad in parse_ingredientes_texto(ingredientes):
        ingrediente = ingredientes_repo.obtener_o_crear(ing_nombre)
        ingredientes_resueltos.append(
            IngredienteReceta(ingrediente=ingrediente, cantidad=cantidad, unidad=unidad)
        )

    return Receta(
        nombre=nombre.strip(),
        descripcion=descripcion or None,
        categoria_id=int(categoria_id) if categoria_id else None,
        tiempo_preparacion_min=int(tiempo_preparacion_min) if tiempo_preparacion_min else None,
        porciones=int(porciones) if porciones else None,
        dificultad=dificultad,
        ingredientes=ingredientes_resueltos,
        pasos=construir_pasos(parse_pasos_texto(pasos)),
    )

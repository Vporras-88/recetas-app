"""Controlador web de recetas: rutas FastAPI que usan el Modelo y renderizan Vistas."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from recetas_app.models import (
    DIFICULTADES_VALIDAS,
    TIPOS_COMIDA_VALIDOS,
    CategoriaRepository,
    IngredienteReceta,
    IngredienteRepository,
    Receta,
    RecetaIngredienteRepository,
    RecetaRepository,
)
from recetas_app.web.dependencies import get_db
from recetas_app.web.forms import (
    FotoInvalidaError,
    construir_pasos,
    eliminar_archivo_foto,
    formatear_ingredientes,
    formatear_pasos,
    guardar_foto,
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
    tipo_comida: str = "",
    connection=Depends(get_db),
):
    recetas_repo = RecetaRepository(connection)
    categoria_id_val = int(categoria_id) if categoria_id else None
    dificultad_val = dificultad or None
    tipo_comida_val = tipo_comida or None

    if q:
        recetas = recetas_repo.buscar_por_nombre(q)
    elif ingrediente:
        ids = RecetaIngredienteRepository(connection).buscar_recetas_por_ingrediente(ingrediente)
        recetas = recetas_repo.buscar_por_ids(ids)
    else:
        recetas = recetas_repo.listar(
            categoria_id=categoria_id_val, dificultad=dificultad_val, tipo_comida=tipo_comida_val
        )

    if q or ingrediente:
        # buscar_por_nombre / buscar_por_ids no aplican filtros extra: se hace aquí.
        if categoria_id_val is not None:
            recetas = [r for r in recetas if r.categoria_id == categoria_id_val]
        if dificultad_val is not None:
            recetas = [r for r in recetas if r.dificultad == dificultad_val]
        if tipo_comida_val is not None:
            recetas = [r for r in recetas if r.tipo_comida == tipo_comida_val]

    return templates.TemplateResponse(
        request,
        "recetas_list.html",
        {
            "recetas": recetas,
            "nombres_categoria": _nombres_categoria(connection),
            "categorias": CategoriaRepository(connection).listar(),
            "dificultades": DIFICULTADES_VALIDAS,
            "tipos_comida": TIPOS_COMIDA_VALIDOS,
            "filtros": {
                "q": q,
                "ingrediente": ingrediente,
                "categoria_id": categoria_id_val,
                "dificultad": dificultad_val,
                "tipo_comida": tipo_comida_val,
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
            "tipos_comida": TIPOS_COMIDA_VALIDOS,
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
    tipo_comida: str = Form(""),
    ingredientes: str = Form(""),
    pasos: str = Form(""),
    foto: UploadFile | None = File(None),
    connection=Depends(get_db),
):
    error = _validar_datos_receta(nombre, dificultad, tipo_comida)
    if error:
        return RedirectResponse(f"/recetas/nueva?error={quote(error)}", status_code=303)

    try:
        foto_nombre = guardar_foto(foto)
    except FotoInvalidaError as exc:
        return RedirectResponse(f"/recetas/nueva?error={quote(str(exc))}", status_code=303)

    receta = _receta_desde_formulario(
        connection,
        nombre=nombre,
        descripcion=descripcion,
        categoria_id=categoria_id,
        tiempo_preparacion_min=tiempo_preparacion_min,
        porciones=porciones,
        dificultad=dificultad,
        tipo_comida=tipo_comida,
        ingredientes=ingredientes,
        pasos=pasos,
        foto=foto_nombre,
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
            "tipos_comida": TIPOS_COMIDA_VALIDOS,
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
    tipo_comida: str = Form(""),
    ingredientes: str = Form(""),
    pasos: str = Form(""),
    foto: UploadFile | None = File(None),
    eliminar_foto: str = Form(""),
    connection=Depends(get_db),
):
    repo = RecetaRepository(connection)
    if repo.obtener_por_id(receta_id) is None:
        raise HTTPException(status_code=404, detail="Receta no encontrada")

    error = _validar_datos_receta(nombre, dificultad, tipo_comida)
    if error:
        return RedirectResponse(
            f"/recetas/{receta_id}/editar?error={quote(error)}", status_code=303
        )

    try:
        foto_subida = guardar_foto(foto)
    except FotoInvalidaError as exc:
        return RedirectResponse(
            f"/recetas/{receta_id}/editar?error={quote(str(exc))}", status_code=303
        )

    foto_nombre, foto_a_borrar = _resolver_foto_edicion(
        connection, receta_id, foto_subida, bool(eliminar_foto)
    )
    if foto_a_borrar:
        eliminar_archivo_foto(foto_a_borrar)

    receta = _receta_desde_formulario(
        connection,
        nombre=nombre,
        descripcion=descripcion,
        categoria_id=categoria_id,
        tiempo_preparacion_min=tiempo_preparacion_min,
        porciones=porciones,
        dificultad=dificultad,
        tipo_comida=tipo_comida,
        ingredientes=ingredientes,
        pasos=pasos,
        foto=foto_nombre,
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
    if receta.foto:
        eliminar_archivo_foto(receta.foto)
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


def _resolver_foto_edicion(
    connection, receta_id: int, foto_nueva: str | None, eliminar_foto: bool
) -> tuple[str | None, str | None]:
    """Decide de forma atómica el valor final de `foto` y cuál borrar del disco.

    Se ejecuta dentro de una transacción `BEGIN IMMEDIATE`: SQLite solo admite
    un escritor a la vez, así que esto bloquea a otras ediciones concurrentes
    de la misma receta hasta que la transacción termina. Sin esto, dos
    ediciones simultáneas de la misma receta podrían basar su decisión de
    qué borrar en un `foto` "antiguo" ya obsoleto (leído antes de que la
    otra edición terminara), y acabar borrando del disco el archivo que la
    otra acababa de escribir.

    Devuelve (foto_final, foto_a_borrar_del_disco).
    """
    connection.execute("BEGIN IMMEDIATE")
    try:
        fila = connection.execute(
            "SELECT foto FROM receta WHERE id = ?", (receta_id,)
        ).fetchone()
        foto_actual = fila["foto"] if fila else None
        foto_final = foto_nueva
        if foto_final is None:
            # No se subió una foto nueva: mantener la actual, salvo que se pidiera quitarla.
            foto_final = None if eliminar_foto else foto_actual
        connection.execute("UPDATE receta SET foto = ? WHERE id = ?", (foto_final, receta_id))
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    foto_a_borrar = foto_actual if foto_actual and foto_actual != foto_final else None
    return foto_final, foto_a_borrar


def _validar_datos_receta(nombre: str, dificultad: str, tipo_comida: str = "") -> str | None:
    """Valida los campos que la BD exige (NOT NULL / CHECK) antes de tocar el modelo.

    Devuelve el mensaje de error si algo no es válido, o None si todo está bien.
    """
    if not nombre.strip():
        return "El nombre de la receta no puede estar vacío."
    if dificultad not in DIFICULTADES_VALIDAS:
        opciones = ", ".join(DIFICULTADES_VALIDAS)
        return f"Dificultad no válida: debe ser una de {opciones}."
    if tipo_comida and tipo_comida not in TIPOS_COMIDA_VALIDOS:
        opciones = ", ".join(TIPOS_COMIDA_VALIDOS)
        return f"Tipo de comida no válido: debe ser una de {opciones}."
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
    tipo_comida: str = "",
    foto: str | None = None,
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
        tipo_comida=tipo_comida or None,
        ingredientes=ingredientes_resueltos,
        pasos=construir_pasos(parse_pasos_texto(pasos)),
        foto=foto,
    )

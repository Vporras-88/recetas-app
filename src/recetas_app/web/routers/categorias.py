"""Controlador web de categorías: rutas FastAPI que usan el Modelo y renderizan Vistas."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from recetas_app.models import CategoriaRepository
from recetas_app.web.dependencies import get_db

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

router = APIRouter(prefix="/categorias", tags=["categorias"])
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@router.get("", response_class=HTMLResponse)
def listar(request: Request, connection=Depends(get_db)):
    categorias = CategoriaRepository(connection).listar()
    return templates.TemplateResponse(
        request, "categorias_list.html", {"categorias": categorias}
    )


@router.get("/nueva", response_class=HTMLResponse)
def form_nueva(request: Request):
    return templates.TemplateResponse(request, "categoria_form.html", {})


@router.post("/nueva")
def crear(nombre: str = Form(...), connection=Depends(get_db)):
    nombre = nombre.strip()
    if not nombre:
        return RedirectResponse(
            f"/categorias?error={quote('El nombre de la categoría no puede estar vacío.')}",
            status_code=303,
        )

    repo = CategoriaRepository(connection)
    if repo.existe_nombre(nombre):
        return RedirectResponse(
            f"/categorias?error={quote(f'Ya existe una categoría llamada {nombre!r}.')}",
            status_code=303,
        )
    categoria = repo.crear(nombre)
    return RedirectResponse(
        f"/categorias?msg={quote(f'Categoría {categoria.nombre!r} creada.')}",
        status_code=303,
    )

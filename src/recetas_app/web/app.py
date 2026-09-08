"""Aplicación web (FastAPI): monta las rutas y sirve los estáticos.

Reutiliza el mismo Modelo (repositorios en `recetas_app.models`) que la
CLI; solo cambian la Vista (plantillas Jinja2) y el Controlador (rutas
FastAPI en `recetas_app.web.routers`).
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from recetas_app.database.connection import create_connection
from recetas_app.database.seed import seed_if_empty
from recetas_app.web.routers import categorias, recetas

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def _lifespan(app: FastAPI):
    connection = create_connection()
    try:
        seed_if_empty(connection)
    finally:
        connection.close()
    yield


app = FastAPI(title="Recetas de Cocina", lifespan=_lifespan)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(recetas.router)
app.include_router(categorias.router)


@app.get("/")
def raiz():
    return RedirectResponse("/recetas")


def run() -> None:
    """Punto de entrada para `uv run recetas-app-web`."""
    import uvicorn

    # host 0.0.0.0 para que el puerto sea accesible fuera del contenedor
    # (p. ej. reenvío de puertos en GitHub Codespaces).
    uvicorn.run("recetas_app.web.app:app", host="0.0.0.0", port=8000, reload=False)

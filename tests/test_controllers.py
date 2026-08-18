"""Tests de controladores: se simula la entrada del usuario con monkeypatch,
sustituyendo las funciones de la vista que llaman a input().
"""

from recetas_app.controllers.categoria_controller import CategoriaController
from recetas_app.controllers.receta_controller import RecetaController
from recetas_app.models import Receta
from recetas_app.views import categoria_view, receta_view


def test_categoria_controller_crear(connection, monkeypatch, capsys):
    controller = CategoriaController(connection)
    monkeypatch.setattr(categoria_view, "pedir_nombre_categoria", lambda: "Postres")

    controller.crear()

    categorias = controller._repo.listar()
    assert [c.nombre for c in categorias] == ["Postres"]
    assert "creada con id" in capsys.readouterr().out


def test_categoria_controller_crear_nombre_duplicado(connection, monkeypatch, capsys):
    controller = CategoriaController(connection)
    controller._repo.crear("Postres")
    monkeypatch.setattr(categoria_view, "pedir_nombre_categoria", lambda: "Postres")

    controller.crear()

    assert len(controller._repo.listar()) == 1
    assert "Ya existe" in capsys.readouterr().out


def test_receta_controller_crear_receta_completa(connection, monkeypatch):
    controller = RecetaController(connection)
    monkeypatch.setattr(
        receta_view,
        "pedir_datos_basicos_receta",
        lambda actual=None: {
            "nombre": "Tortilla",
            "descripcion": "Tortilla de patatas",
            "tiempo_preparacion_min": 30,
            "porciones": 4,
            "dificultad": "media",
        },
    )
    monkeypatch.setattr(receta_view, "pedir_categoria_opcional", lambda categorias: None)
    monkeypatch.setattr(
        receta_view, "pedir_ingredientes", lambda: [("Patata", 4.0, "unidad")]
    )
    monkeypatch.setattr(receta_view, "pedir_pasos", lambda: ["Pelar y cortar", "Freír"])

    controller.crear()

    recetas = controller._recetas.listar()
    assert len(recetas) == 1
    receta = controller._recetas.obtener_por_id(recetas[0].id)
    assert receta.nombre == "Tortilla"
    assert len(receta.ingredientes) == 1
    assert receta.ingredientes[0].ingrediente.nombre == "patata"
    assert [p.descripcion for p in receta.pasos] == ["Pelar y cortar", "Freír"]


def test_receta_controller_toggle_favorita(connection, monkeypatch):
    controller = RecetaController(connection)
    creada = controller._recetas.crear(Receta(nombre="Sopa"))
    monkeypatch.setattr(receta_view, "pedir_id_receta", lambda etiqueta="": creada.id)

    controller.toggle_favorita()

    assert controller._recetas.obtener_por_id(creada.id).favorita is True


def test_receta_controller_eliminar_confirmado(connection, monkeypatch):
    controller = RecetaController(connection)
    creada = controller._recetas.crear(Receta(nombre="Sopa"))
    monkeypatch.setattr(receta_view, "pedir_id_receta", lambda etiqueta="": creada.id)
    monkeypatch.setattr("recetas_app.controllers.receta_controller.confirmar", lambda _: True)

    controller.eliminar()

    assert controller._recetas.obtener_por_id(creada.id) is None

"""Tests del controlador de categorías en la CLI.

Se simula la entrada del usuario con monkeypatch, sustituyendo las
funciones de la vista que llaman a input() (pedir_nombre_categoria,
mostrar_menu, pausar).
"""

from recetas_app.controllers.categoria_controller import CategoriaController
from recetas_app.views import categoria_view


class TestCrear:
    def test_crear(self, connection, monkeypatch, capsys):
        controller = CategoriaController(connection)
        monkeypatch.setattr(categoria_view, "pedir_nombre_categoria", lambda: "Postres")

        controller.crear()

        categorias = controller._repo.listar()
        assert [c.nombre for c in categorias] == ["Postres"]
        assert "creada con id" in capsys.readouterr().out

    def test_crear_nombre_duplicado(self, connection, monkeypatch, capsys):
        controller = CategoriaController(connection)
        controller._repo.crear("Postres")
        monkeypatch.setattr(categoria_view, "pedir_nombre_categoria", lambda: "Postres")

        controller.crear()

        assert len(controller._repo.listar()) == 1
        assert "Ya existe" in capsys.readouterr().out


class TestListar:
    def test_listar_sin_categorias(self, connection, monkeypatch, capsys):
        controller = CategoriaController(connection)
        monkeypatch.setattr(
            "recetas_app.controllers.categoria_controller.pausar", lambda: None
        )

        controller.listar()

        salida = capsys.readouterr().out
        assert "Categorías" in salida
        assert "no hay categorías" in salida.lower()

    def test_listar_con_categorias(self, connection, monkeypatch, capsys):
        controller = CategoriaController(connection)
        controller._repo.crear("Postres")
        controller._repo.crear("Sopas")
        monkeypatch.setattr(
            "recetas_app.controllers.categoria_controller.pausar", lambda: None
        )

        controller.listar()

        salida = capsys.readouterr().out
        assert "Postres" in salida
        assert "Sopas" in salida


class TestMenu:
    """Prueba el bucle del menú: enruta cada opción al método correcto."""

    def _simular_opciones(self, monkeypatch, opciones):
        secuencia = iter(opciones)
        monkeypatch.setattr(
            "recetas_app.controllers.categoria_controller.mostrar_menu",
            lambda *_args, **_kwargs: next(secuencia),
        )

    def test_menu_opcion_listar_y_luego_volver(self, connection, monkeypatch, capsys):
        controller = CategoriaController(connection)
        controller._repo.crear("Postres")
        self._simular_opciones(monkeypatch, ["1", "0"])
        monkeypatch.setattr(
            "recetas_app.controllers.categoria_controller.pausar", lambda: None
        )

        controller.menu()  # debe listar y luego salir sin colgarse

        assert "Postres" in capsys.readouterr().out

    def test_menu_opcion_crear_y_luego_volver(self, connection, monkeypatch):
        controller = CategoriaController(connection)
        self._simular_opciones(monkeypatch, ["2", "0"])
        monkeypatch.setattr(categoria_view, "pedir_nombre_categoria", lambda: "Sopas")

        controller.menu()

        assert controller._repo.existe_nombre("Sopas")

    def test_menu_opcion_invalida_muestra_error_y_continua(
        self, connection, monkeypatch, capsys
    ):
        controller = CategoriaController(connection)
        self._simular_opciones(monkeypatch, ["9", "0"])

        controller.menu()  # no debe lanzar excepción ni colgarse

        assert "no válida" in capsys.readouterr().out.lower()

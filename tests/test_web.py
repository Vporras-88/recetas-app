"""Tests de la interfaz web (FastAPI): controladores y flujo de formularios.

Usan una base de datos SQLite en memoria (fixture `connection`) inyectada
en la app vía dependency override (fixture `client`, en conftest.py), así
que no tocan la base de datos real del proyecto.
"""

import pytest

from recetas_app.models import (
    CategoriaRepository,
    IngredienteReceta,
    IngredienteRepository,
    Paso,
    Receta,
    RecetaRepository,
)


def _crear_receta(connection, **kwargs) -> Receta:
    datos = {"nombre": "Receta de prueba", "dificultad": "fácil"}
    datos.update(kwargs)
    return RecetaRepository(connection).crear(Receta(**datos))


class TestRaiz:
    def test_raiz_redirige_a_recetas(self, client):
        response = client.get("/", follow_redirects=False)

        assert response.status_code in (302, 307)
        assert response.headers["location"] == "/recetas"


class TestListadoRecetas:
    def test_listado_vacio_muestra_mensaje(self, client):
        response = client.get("/recetas")

        assert response.status_code == 200
        assert "No hay recetas" in response.text

    def test_listado_muestra_recetas_existentes(self, client, connection):
        _crear_receta(connection, nombre="Tortilla")
        _crear_receta(connection, nombre="Sopa")

        response = client.get("/recetas")

        assert "Tortilla" in response.text
        assert "Sopa" in response.text

    def test_filtrar_por_dificultad(self, client, connection):
        _crear_receta(connection, nombre="Ensalada", dificultad="fácil")
        _crear_receta(connection, nombre="Paella", dificultad="difícil")

        response = client.get("/recetas", params={"dificultad": "difícil"})

        assert "Paella" in response.text
        assert "Ensalada" not in response.text

    def test_filtrar_por_categoria(self, client, connection):
        categoria = CategoriaRepository(connection).crear("Postres")
        otra_categoria = CategoriaRepository(connection).crear("Sopas")
        _crear_receta(connection, nombre="Flan", categoria_id=categoria.id)
        _crear_receta(connection, nombre="Crema", categoria_id=otra_categoria.id)

        response = client.get("/recetas", params={"categoria_id": str(categoria.id)})

        assert "Flan" in response.text
        assert "Crema" not in response.text

    def test_buscar_por_nombre(self, client, connection):
        _crear_receta(connection, nombre="Bizcocho de limón")
        _crear_receta(connection, nombre="Sopa de pescado")

        response = client.get("/recetas", params={"q": "bizcocho"})

        assert "Bizcocho de limón" in response.text
        assert "Sopa de pescado" not in response.text

    def test_buscar_por_ingrediente(self, client, connection):
        repo = RecetaRepository(connection)
        ingredientes_repo = IngredienteRepository(connection)
        harina = ingredientes_repo.obtener_o_crear("harina")
        repo.crear(
            Receta(
                nombre="Pan casero",
                ingredientes=[IngredienteReceta(ingrediente=harina, cantidad=500, unidad="g")],
            )
        )
        repo.crear(Receta(nombre="Ensalada verde"))

        response = client.get("/recetas", params={"ingrediente": "harina"})

        assert "Pan casero" in response.text
        assert "Ensalada verde" not in response.text

    def test_combina_busqueda_por_nombre_con_filtro_de_categoria(self, client, connection):
        postres = CategoriaRepository(connection).crear("Postres")
        sopas = CategoriaRepository(connection).crear("Sopas")
        _crear_receta(connection, nombre="Bizcocho de limón", categoria_id=postres.id)
        _crear_receta(connection, nombre="Bizcocho de sopa", categoria_id=sopas.id)

        response = client.get(
            "/recetas", params={"q": "bizcocho", "categoria_id": str(postres.id)}
        )

        assert "Bizcocho de limón" in response.text
        assert "Bizcocho de sopa" not in response.text


class TestDetalleReceta:
    def test_detalle_muestra_ingredientes_y_pasos(self, client, connection):
        ingredientes_repo = IngredienteRepository(connection)
        huevo = ingredientes_repo.obtener_o_crear("huevo")
        receta = RecetaRepository(connection).crear(
            Receta(
                nombre="Tortilla",
                ingredientes=[IngredienteReceta(ingrediente=huevo, cantidad=3, unidad="unidad")],
                pasos=[Paso(numero_orden=1, descripcion="Batir los huevos")],
            )
        )

        response = client.get(f"/recetas/{receta.id}")

        assert response.status_code == 200
        assert "Tortilla" in response.text
        assert "huevo" in response.text
        assert "Batir los huevos" in response.text

    def test_detalle_receta_inexistente_da_404(self, client):
        response = client.get("/recetas/999")

        assert response.status_code == 404


class TestCrearReceta:
    def test_formulario_nueva_carga_ok(self, client):
        response = client.get("/recetas/nueva")

        assert response.status_code == 200
        assert "Nueva receta" in response.text

    def test_crear_receta_completa(self, client, connection):
        response = client.post(
            "/recetas/nueva",
            data={
                "nombre": "Tortilla de patatas",
                "descripcion": "Clásico español",
                "categoria_id": "",
                "tiempo_preparacion_min": "30",
                "porciones": "4",
                "dificultad": "media",
                "ingredientes": "patata; 4; unidad\nhuevo; 6; unidad\nsal",
                "pasos": "Pelar y cortar\nFreír\nCuajar en sartén",
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "Tortilla de patatas" in response.text
        assert "patata" in response.text
        assert "Cuajar en sartén" in response.text

        resumen = RecetaRepository(connection).listar()[0]
        receta = RecetaRepository(connection).obtener_por_id(resumen.id)
        assert receta.tiempo_preparacion_min == 30
        assert len(receta.ingredientes) == 3
        assert len(receta.pasos) == 3

    def test_crear_receta_redirige_al_detalle_con_303(self, client):
        response = client.post(
            "/recetas/nueva",
            data={
                "nombre": "Sopa",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "fácil",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=False,
        )

        assert response.status_code == 303
        assert response.headers["location"].startswith("/recetas/1?msg=")

    def test_crear_receta_nombre_vacio_no_se_guarda(self, client, connection):
        response = client.post(
            "/recetas/nueva",
            data={
                "nombre": "   ",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "fácil",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "no puede estar vacío" in response.text
        assert RecetaRepository(connection).listar() == []

    def test_crear_receta_dificultad_invalida_no_se_guarda(self, client, connection):
        response = client.post(
            "/recetas/nueva",
            data={
                "nombre": "Receta rara",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "extrema",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "no válida" in response.text.lower()
        assert RecetaRepository(connection).listar() == []

    def test_ingrediente_repetido_no_se_duplica_en_el_catalogo(self, client, connection):
        for _ in range(2):
            client.post(
                "/recetas/nueva",
                data={
                    "nombre": "Receta",
                    "descripcion": "",
                    "categoria_id": "",
                    "tiempo_preparacion_min": "",
                    "porciones": "",
                    "dificultad": "fácil",
                    "ingredientes": "harina; 100; g",
                    "pasos": "",
                },
            )

        assert len(IngredienteRepository(connection).listar()) == 1


class TestEditarReceta:
    def test_formulario_editar_precarga_datos_existentes(self, client, connection):
        ingredientes_repo = IngredienteRepository(connection)
        harina = ingredientes_repo.obtener_o_crear("harina")
        receta = RecetaRepository(connection).crear(
            Receta(
                nombre="Bizcocho",
                dificultad="media",
                ingredientes=[
                    IngredienteReceta(ingrediente=harina, cantidad=200, unidad="g")
                ],
                pasos=[Paso(numero_orden=1, descripcion="Mezclar todo")],
            )
        )

        response = client.get(f"/recetas/{receta.id}/editar")

        assert response.status_code == 200
        assert 'value="Bizcocho"' in response.text
        assert "harina; 200; g" in response.text
        assert "Mezclar todo" in response.text

    def test_editar_reemplaza_ingredientes_y_pasos_anteriores(self, client, connection):
        ingredientes_repo = IngredienteRepository(connection)
        harina = ingredientes_repo.obtener_o_crear("harina")
        receta = RecetaRepository(connection).crear(
            Receta(
                nombre="Bizcocho",
                dificultad="media",
                ingredientes=[
                    IngredienteReceta(ingrediente=harina, cantidad=200, unidad="g")
                ],
                pasos=[Paso(numero_orden=1, descripcion="Paso viejo")],
            )
        )

        client.post(
            f"/recetas/{receta.id}/editar",
            data={
                "nombre": "Bizcocho",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "media",
                "ingredientes": "azúcar; 100; g",
                "pasos": "Paso nuevo",
            },
        )

        actualizada = RecetaRepository(connection).obtener_por_id(receta.id)
        assert [i.ingrediente.nombre for i in actualizada.ingredientes] == ["azúcar"]
        assert [p.descripcion for p in actualizada.pasos] == ["Paso nuevo"]

    def test_editar_redirige_al_detalle_con_303(self, client, connection):
        receta = _crear_receta(connection, nombre="Original")

        response = client.post(
            f"/recetas/{receta.id}/editar",
            data={
                "nombre": "Editada",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "fácil",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=False,
        )

        assert response.status_code == 303
        assert response.headers["location"].startswith(f"/recetas/{receta.id}?msg=")

    def test_editar_receta_nombre_vacio_no_actualiza(self, client, connection):
        receta = _crear_receta(connection, nombre="Original")

        response = client.post(
            f"/recetas/{receta.id}/editar",
            data={
                "nombre": "   ",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "fácil",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "no puede estar vacío" in response.text
        assert RecetaRepository(connection).obtener_por_id(receta.id).nombre == "Original"

    def test_editar_receta_dificultad_invalida_no_actualiza(self, client, connection):
        receta = _crear_receta(connection, nombre="Original", dificultad="fácil")

        response = client.post(
            f"/recetas/{receta.id}/editar",
            data={
                "nombre": "Original",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "extrema",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "no válida" in response.text.lower()
        assert RecetaRepository(connection).obtener_por_id(receta.id).dificultad == "fácil"

    def test_editar_receta_actualiza_campos(self, client, connection):
        receta = _crear_receta(connection, nombre="Original", dificultad="fácil")

        response = client.post(
            f"/recetas/{receta.id}/editar",
            data={
                "nombre": "Editada",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "dificultad": "difícil",
                "ingredientes": "",
                "pasos": "",
            },
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "Editada" in response.text
        actualizada = RecetaRepository(connection).obtener_por_id(receta.id)
        assert actualizada.nombre == "Editada"
        assert actualizada.dificultad == "difícil"

    def test_editar_receta_inexistente_da_404(self, client):
        response = client.post(
            "/recetas/999/editar",
            data={
                "nombre": "Nada",
                "dificultad": "fácil",
                "descripcion": "",
                "categoria_id": "",
                "tiempo_preparacion_min": "",
                "porciones": "",
                "ingredientes": "",
                "pasos": "",
            },
        )

        assert response.status_code == 404


class TestEliminarReceta:
    def test_eliminar_receta(self, client, connection):
        receta = _crear_receta(connection, nombre="A borrar")

        response = client.post(f"/recetas/{receta.id}/eliminar", follow_redirects=True)

        assert response.status_code == 200
        assert "eliminada" in response.text
        assert RecetaRepository(connection).obtener_por_id(receta.id) is None

    def test_eliminar_receta_inexistente_da_404(self, client):
        response = client.post("/recetas/999/eliminar")

        assert response.status_code == 404

    def test_eliminar_receta_redirige_al_listado_con_303(self, client, connection):
        receta = _crear_receta(connection, nombre="A borrar")

        response = client.post(f"/recetas/{receta.id}/eliminar", follow_redirects=False)

        assert response.status_code == 303
        assert response.headers["location"].startswith("/recetas?msg=")


class TestFavorita:
    def test_toggle_favorita(self, client, connection):
        receta = _crear_receta(connection, nombre="Favorita")

        response = client.post(f"/recetas/{receta.id}/favorita", follow_redirects=True)

        assert response.status_code == 200
        assert RecetaRepository(connection).obtener_por_id(receta.id).favorita is True

        client.post(f"/recetas/{receta.id}/favorita")
        assert RecetaRepository(connection).obtener_por_id(receta.id).favorita is False

    def test_toggle_favorita_redirige_al_detalle_con_303(self, client, connection):
        receta = _crear_receta(connection, nombre="Favorita")

        response = client.post(f"/recetas/{receta.id}/favorita", follow_redirects=False)

        assert response.status_code == 303
        assert response.headers["location"] == f"/recetas/{receta.id}"

    def test_toggle_favorita_inexistente_da_404(self, client):
        response = client.post("/recetas/999/favorita")

        assert response.status_code == 404

    def test_favorita_muestra_estrella_en_el_listado(self, client, connection):
        receta = _crear_receta(connection, nombre="Favorita")
        RecetaRepository(connection).toggle_favorita(receta.id)

        response = client.get("/recetas")

        assert "⭐" in response.text
        assert "Quitar de favoritas" in response.text


class TestCategoriasWeb:
    def test_listado_categorias_vacio(self, client):
        response = client.get("/categorias")

        assert response.status_code == 200
        assert "no hay categor" in response.text.lower()

    def test_listado_categorias_con_datos(self, client, connection):
        CategoriaRepository(connection).crear("Sopas")
        CategoriaRepository(connection).crear("Postres")

        response = client.get("/categorias")

        assert response.status_code == 200
        assert "Sopas" in response.text
        assert "Postres" in response.text
        # el repositorio ordena alfabéticamente: Postres debe aparecer antes que Sopas
        assert response.text.index("Postres") < response.text.index("Sopas")

    def test_formulario_nueva_carga_ok(self, client):
        response = client.get("/categorias/nueva")

        assert response.status_code == 200
        assert "Nueva categoría" in response.text
        assert 'name="nombre"' in response.text

    def test_crear_categoria(self, client, connection):
        response = client.post(
            "/categorias/nueva", data={"nombre": "Postres"}, follow_redirects=False
        )

        assert response.status_code == 303
        assert response.headers["location"].startswith("/categorias?msg=")
        assert CategoriaRepository(connection).existe_nombre("Postres")

    def test_crear_categoria_quita_espacios_al_guardar(self, client, connection):
        response = client.post(
            "/categorias/nueva", data={"nombre": "  Postres  "}, follow_redirects=True
        )

        assert response.status_code == 200
        categorias = CategoriaRepository(connection).listar()
        assert [c.nombre for c in categorias] == ["Postres"]

    def test_crear_categoria_duplicada_muestra_error(self, client, connection):
        CategoriaRepository(connection).crear("Postres")

        response = client.post(
            "/categorias/nueva", data={"nombre": "Postres"}, follow_redirects=True
        )

        assert response.status_code == 200
        assert "Ya existe" in response.text
        assert len(CategoriaRepository(connection).listar()) == 1

    def test_crear_categoria_nombre_vacio_no_se_guarda(self, client, connection):
        response = client.post(
            "/categorias/nueva", data={"nombre": "   "}, follow_redirects=True
        )

        assert response.status_code == 200
        assert "no puede estar vacío" in response.text
        assert CategoriaRepository(connection).listar() == []

    def test_categoria_creada_aparece_en_filtro_de_recetas(self, client, connection):
        CategoriaRepository(connection).crear("Postres")

        response = client.get("/recetas")

        assert response.status_code == 200
        assert "Postres" in response.text


class TestFotoReceta:
    """Sube fotos reales a través del cliente HTTP; redirige UPLOADS_DIR a un
    directorio temporal para no escribir en `static/uploads` del proyecto.
    """

    @pytest.fixture(autouse=True)
    def _uploads_dir_temporal(self, tmp_path, monkeypatch):
        monkeypatch.setattr("recetas_app.web.forms.UPLOADS_DIR", tmp_path)
        self.uploads_dir = tmp_path

    def _datos_receta(self, **overrides):
        datos = {
            "nombre": "Con foto",
            "descripcion": "",
            "categoria_id": "",
            "tiempo_preparacion_min": "",
            "porciones": "",
            "dificultad": "fácil",
            "ingredientes": "",
            "pasos": "",
        }
        datos.update(overrides)
        return datos

    def test_crear_receta_con_foto_valida_la_guarda_en_disco(self, client, connection):
        contenido = b"\xff\xd8\xff" + b"contenido jpeg de prueba"

        response = client.post(
            "/recetas/nueva",
            data=self._datos_receta(),
            files={"foto": ("foto.jpg", contenido, "image/jpeg")},
            follow_redirects=True,
        )

        assert response.status_code == 200
        receta = RecetaRepository(connection).obtener_por_id(
            RecetaRepository(connection).listar()[0].id
        )
        assert receta.foto is not None
        assert (self.uploads_dir / receta.foto).read_bytes() == contenido

    def test_crear_receta_con_foto_invalida_muestra_error_y_no_crea(self, client, connection):
        response = client.post(
            "/recetas/nueva",
            data=self._datos_receta(nombre="Con foto mala"),
            files={"foto": ("foto.jpg", b"esto no es una imagen", "image/jpeg")},
            follow_redirects=True,
        )

        assert response.status_code == 200
        assert "no es una imagen válida" in response.text
        assert RecetaRepository(connection).listar() == []
        assert list(self.uploads_dir.iterdir()) == []

    def test_editar_con_foto_nueva_borra_la_foto_anterior_del_disco(self, client, connection):
        contenido_viejo = b"\xff\xd8\xff" + b"foto vieja"
        contenido_nuevo = b"\xff\xd8\xff" + b"foto nueva"

        creada = client.post(
            "/recetas/nueva",
            data=self._datos_receta(),
            files={"foto": ("vieja.jpg", contenido_viejo, "image/jpeg")},
            follow_redirects=False,
        )
        receta_id = int(creada.headers["location"].split("/")[2].split("?")[0])
        foto_vieja = RecetaRepository(connection).obtener_por_id(receta_id).foto
        assert (self.uploads_dir / foto_vieja).exists()

        client.post(
            f"/recetas/{receta_id}/editar",
            data=self._datos_receta(),
            files={"foto": ("nueva.jpg", contenido_nuevo, "image/jpeg")},
        )

        actualizada = RecetaRepository(connection).obtener_por_id(receta_id)
        assert actualizada.foto != foto_vieja
        assert not (self.uploads_dir / foto_vieja).exists()
        assert (self.uploads_dir / actualizada.foto).read_bytes() == contenido_nuevo

    def test_editar_sin_subir_foto_nueva_mantiene_la_existente(self, client, connection):
        contenido = b"\xff\xd8\xff" + b"foto original"

        creada = client.post(
            "/recetas/nueva",
            data=self._datos_receta(),
            files={"foto": ("foto.jpg", contenido, "image/jpeg")},
            follow_redirects=False,
        )
        receta_id = int(creada.headers["location"].split("/")[2].split("?")[0])
        foto_original = RecetaRepository(connection).obtener_por_id(receta_id).foto

        client.post(f"/recetas/{receta_id}/editar", data=self._datos_receta(nombre="Editada"))

        actualizada = RecetaRepository(connection).obtener_por_id(receta_id)
        assert actualizada.foto == foto_original
        assert (self.uploads_dir / foto_original).exists()

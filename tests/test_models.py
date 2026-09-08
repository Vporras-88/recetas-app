from recetas_app.models import (
    Categoria,
    CategoriaRepository,
    IngredienteReceta,
    IngredienteRepository,
    Paso,
    Receta,
    RecetaIngredienteRepository,
    RecetaRepository,
)


class TestCategoriaRepository:
    def test_crear_y_listar(self, connection):
        repo = CategoriaRepository(connection)
        repo.crear("Postres")
        repo.crear("Sopas")

        categorias = repo.listar()

        assert [c.nombre for c in categorias] == ["Postres", "Sopas"]

    def test_existe_nombre(self, connection):
        repo = CategoriaRepository(connection)
        repo.crear("Postres")

        assert repo.existe_nombre("Postres") is True
        assert repo.existe_nombre("Ensaladas") is False


class TestIngredienteRepository:
    def test_obtener_o_crear_no_duplica(self, connection):
        repo = IngredienteRepository(connection)

        primero = repo.obtener_o_crear("Cebolla")
        segundo = repo.obtener_o_crear("cebolla")  # distinta capitalización

        assert primero.id == segundo.id
        assert len(repo.listar()) == 1

    def test_obtener_o_crear_normaliza_espacios_y_mayusculas(self, connection):
        repo = IngredienteRepository(connection)

        ingrediente = repo.obtener_o_crear("  Harina de Trigo  ")

        assert ingrediente.nombre == "harina de trigo"

    def test_obtener_o_crear_nombres_distintos_no_se_mezclan(self, connection):
        repo = IngredienteRepository(connection)

        harina = repo.obtener_o_crear("harina")
        azucar = repo.obtener_o_crear("azúcar")

        assert harina.id != azucar.id
        assert len(repo.listar()) == 2

    def test_listar_vacio(self, connection):
        repo = IngredienteRepository(connection)

        assert repo.listar() == []

    def test_listar_ordena_alfabeticamente(self, connection):
        repo = IngredienteRepository(connection)
        repo.obtener_o_crear("zanahoria")
        repo.obtener_o_crear("ajo")
        repo.obtener_o_crear("melón")

        nombres = [i.nombre for i in repo.listar()]

        assert nombres == ["ajo", "melón", "zanahoria"]


class TestRecetaIngredienteRepository:
    def _crear_receta_con_ingredientes(self, connection, nombre="Bizcocho") -> Receta:
        ingredientes_repo = IngredienteRepository(connection)
        harina = ingredientes_repo.obtener_o_crear("harina")
        azucar = ingredientes_repo.obtener_o_crear("azúcar")
        return RecetaRepository(connection).crear(
            Receta(
                nombre=nombre,
                ingredientes=[
                    IngredienteReceta(ingrediente=harina, cantidad=300, unidad="g"),
                    IngredienteReceta(ingrediente=azucar, cantidad=200, unidad="g"),
                ],
            )
        )

    def test_listar_por_receta_vacio_si_no_tiene_ingredientes(self, connection):
        receta = RecetaRepository(connection).crear(Receta(nombre="Agua con sal"))
        ri_repo = RecetaIngredienteRepository(connection)

        assert ri_repo.listar_por_receta(receta.id) == []

    def test_listar_por_receta_ordena_por_nombre_de_ingrediente(self, connection):
        receta = self._crear_receta_con_ingredientes(connection)
        ri_repo = RecetaIngredienteRepository(connection)

        resultado = ri_repo.listar_por_receta(receta.id)

        assert [i.ingrediente.nombre for i in resultado] == ["azúcar", "harina"]

    def test_reemplazar_ingredientes_sustituye_los_anteriores(self, connection):
        receta = self._crear_receta_con_ingredientes(connection)
        ri_repo = RecetaIngredienteRepository(connection)
        ingredientes_repo = IngredienteRepository(connection)
        sal = ingredientes_repo.obtener_o_crear("sal")

        ri_repo.reemplazar_ingredientes(
            receta.id, [IngredienteReceta(ingrediente=sal, cantidad=1, unidad="cucharadita")]
        )

        resultado = ri_repo.listar_por_receta(receta.id)
        assert [i.ingrediente.nombre for i in resultado] == ["sal"]

    def test_reemplazar_ingredientes_con_lista_vacia_los_deja_sin_ninguno(self, connection):
        receta = self._crear_receta_con_ingredientes(connection)
        ri_repo = RecetaIngredienteRepository(connection)

        ri_repo.reemplazar_ingredientes(receta.id, [])

        assert ri_repo.listar_por_receta(receta.id) == []

    def test_buscar_recetas_por_ingrediente_es_insensible_a_mayusculas(self, connection):
        receta = self._crear_receta_con_ingredientes(connection)
        ri_repo = RecetaIngredienteRepository(connection)

        assert ri_repo.buscar_recetas_por_ingrediente("HARINA") == [receta.id]

    def test_buscar_recetas_por_ingrediente_coincidencia_parcial(self, connection):
        receta = self._crear_receta_con_ingredientes(connection)
        ri_repo = RecetaIngredienteRepository(connection)

        assert ri_repo.buscar_recetas_por_ingrediente("ari") == [receta.id]

    def test_buscar_recetas_por_ingrediente_sin_coincidencias(self, connection):
        self._crear_receta_con_ingredientes(connection)
        ri_repo = RecetaIngredienteRepository(connection)

        assert ri_repo.buscar_recetas_por_ingrediente("chocolate") == []

    def test_buscar_recetas_por_ingrediente_devuelve_varias_recetas(self, connection):
        receta1 = self._crear_receta_con_ingredientes(connection, nombre="Bizcocho")
        receta2 = self._crear_receta_con_ingredientes(connection, nombre="Magdalenas")
        ri_repo = RecetaIngredienteRepository(connection)

        ids = ri_repo.buscar_recetas_por_ingrediente("harina")

        assert set(ids) == {receta1.id, receta2.id}


class TestRecetaRepository:
    def _crear_receta_ejemplo(self, connection) -> Receta:
        ingredientes_repo = IngredienteRepository(connection)
        harina = ingredientes_repo.obtener_o_crear("Harina")
        azucar = ingredientes_repo.obtener_o_crear("Azúcar")

        receta = Receta(
            nombre="Bizcocho",
            descripcion="Bizcocho esponjoso",
            tiempo_preparacion_min=45,
            porciones=8,
            dificultad="media",
            ingredientes=[
                IngredienteReceta(ingrediente=harina, cantidad=300, unidad="g"),
                IngredienteReceta(ingrediente=azucar, cantidad=200, unidad="g"),
            ],
            pasos=[
                Paso(numero_orden=1, descripcion="Mezclar los ingredientes secos"),
                Paso(numero_orden=2, descripcion="Hornear 40 minutos"),
            ],
        )
        return RecetaRepository(connection).crear(receta)

    def test_crear_y_obtener_por_id(self, connection):
        creada = self._crear_receta_ejemplo(connection)

        repo = RecetaRepository(connection)
        obtenida = repo.obtener_por_id(creada.id)

        assert obtenida is not None
        assert obtenida.nombre == "Bizcocho"
        assert len(obtenida.ingredientes) == 2
        assert len(obtenida.pasos) == 2
        assert obtenida.pasos[0].descripcion == "Mezclar los ingredientes secos"

    def test_listar_filtra_por_dificultad(self, connection):
        self._crear_receta_ejemplo(connection)
        repo = RecetaRepository(connection)
        facil = Receta(nombre="Ensalada", dificultad="fácil")
        repo.crear(facil)

        resultado = repo.listar(dificultad="fácil")

        assert [r.nombre for r in resultado] == ["Ensalada"]

    def test_eliminar_receta_borra_pasos_e_ingredientes_en_cascada(self, connection):
        creada = self._crear_receta_ejemplo(connection)
        repo = RecetaRepository(connection)

        repo.eliminar(creada.id)

        assert repo.obtener_por_id(creada.id) is None
        ri_repo = RecetaIngredienteRepository(connection)
        assert ri_repo.listar_por_receta(creada.id) == []

    def test_toggle_favorita(self, connection):
        creada = self._crear_receta_ejemplo(connection)
        repo = RecetaRepository(connection)

        nuevo_valor = repo.toggle_favorita(creada.id)
        assert nuevo_valor is True
        assert repo.obtener_por_id(creada.id).favorita is True

        nuevo_valor = repo.toggle_favorita(creada.id)
        assert nuevo_valor is False

    def test_buscar_por_nombre(self, connection):
        self._crear_receta_ejemplo(connection)
        repo = RecetaRepository(connection)

        resultado = repo.buscar_por_nombre("bizc")

        assert len(resultado) == 1
        assert resultado[0].nombre == "Bizcocho"

    def test_buscar_recetas_por_ingrediente(self, connection):
        creada = self._crear_receta_ejemplo(connection)
        ri_repo = RecetaIngredienteRepository(connection)

        ids = ri_repo.buscar_recetas_por_ingrediente("harina")

        assert ids == [creada.id]

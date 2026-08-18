"""Tests del parseo/formateo de ingredientes en el formulario web (web/forms.py)."""

from recetas_app.models import Ingrediente, IngredienteReceta
from recetas_app.web.forms import formatear_ingredientes, parse_ingredientes_texto


class TestParseIngredientesTexto:
    def test_parsea_nombre_cantidad_y_unidad(self):
        resultado = parse_ingredientes_texto("harina; 250; g")

        assert resultado == [("harina", 250.0, "g")]

    def test_parsea_varias_lineas(self):
        resultado = parse_ingredientes_texto("harina; 250; g\nhuevo; 3; unidad")

        assert resultado == [("harina", 250.0, "g"), ("huevo", 3.0, "unidad")]

    def test_ignora_lineas_vacias(self):
        resultado = parse_ingredientes_texto("harina; 250; g\n\n   \nhuevo; 3; unidad")

        assert len(resultado) == 2

    def test_solo_nombre_sin_cantidad_ni_unidad(self):
        resultado = parse_ingredientes_texto("sal")

        assert resultado == [("sal", None, None)]

    def test_nombre_con_cantidad_pero_sin_unidad(self):
        resultado = parse_ingredientes_texto("huevo; 3")

        assert resultado == [("huevo", 3.0, None)]

    def test_admite_coma_como_separador_decimal(self):
        resultado = parse_ingredientes_texto("aceite; 1,5; taza")

        assert resultado == [("aceite", 1.5, "taza")]

    def test_cantidad_no_numerica_se_ignora_sin_romper_el_resto(self):
        resultado = parse_ingredientes_texto("harina; bastante; g")

        assert resultado == [("harina", None, "g")]

    def test_linea_sin_nombre_se_descarta(self):
        resultado = parse_ingredientes_texto("; 250; g\nharina; 250; g")

        assert resultado == [("harina", 250.0, "g")]

    def test_recorta_espacios_alrededor_de_cada_campo(self):
        resultado = parse_ingredientes_texto("  harina  ;  250  ;  g  ")

        assert resultado == [("harina", 250.0, "g")]

    def test_texto_vacio_devuelve_lista_vacia(self):
        assert parse_ingredientes_texto("") == []
        assert parse_ingredientes_texto("   \n   ") == []


class TestFormatearIngredientes:
    def test_formatea_con_cantidad_y_unidad(self):
        item = IngredienteReceta(
            ingrediente=Ingrediente(id=1, nombre="harina"), cantidad=250, unidad="g"
        )

        assert formatear_ingredientes([item]) == "harina; 250; g"

    def test_formatea_varios_ingredientes_en_varias_lineas(self):
        items = [
            IngredienteReceta(ingrediente=Ingrediente(id=1, nombre="harina"), cantidad=250, unidad="g"),
            IngredienteReceta(ingrediente=Ingrediente(id=2, nombre="huevo"), cantidad=3, unidad="unidad"),
        ]

        assert formatear_ingredientes(items) == "harina; 250; g\nhuevo; 3; unidad"

    def test_formatea_sin_cantidad_ni_unidad(self):
        item = IngredienteReceta(ingrediente=Ingrediente(id=1, nombre="sal"), cantidad=None, unidad=None)

        assert formatear_ingredientes([item]) == "sal"

    def test_formatea_numeros_decimales_sin_ceros_sobrantes(self):
        item = IngredienteReceta(
            ingrediente=Ingrediente(id=1, nombre="aceite"), cantidad=1.5, unidad="taza"
        )

        assert formatear_ingredientes([item]) == "aceite; 1.5; taza"

    def test_lista_vacia_devuelve_texto_vacio(self):
        assert formatear_ingredientes([]) == ""

    def test_round_trip_parse_de_formatear(self):
        """Lo que se formatea para precargar el form, al reenviarse, debe parsear igual."""
        items = [
            IngredienteReceta(ingrediente=Ingrediente(id=1, nombre="harina"), cantidad=250, unidad="g"),
            IngredienteReceta(ingrediente=Ingrediente(id=2, nombre="sal"), cantidad=None, unidad=None),
        ]

        texto = formatear_ingredientes(items)
        parseado = parse_ingredientes_texto(texto)

        assert parseado == [("harina", 250.0, "g"), ("sal", None, None)]
